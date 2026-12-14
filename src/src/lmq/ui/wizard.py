"""The "New machine" dialog: builds a `reims-ctl create` command and runs it with live output.
Sources: macOS downloaded from Apple by reims-ctl (after a consent dialog with the size), an
installer image of your own, or a disk that already has macOS."""
import threading

from gi.repository import Adw, GLib, Gtk

from .. import host, reims
from ..i18n import _
from .common import IMAGE_PATTERNS, FileRow, alert, wide_page
from .task import TaskDialog

SOURCES = ("apple", "image", "disk")


def default_ram_gib(mem=None):
    """8 GiB where that leaves the host its reserve right now, else less, but never below the 4 GiB
    macOS needs (the start's memory check then says what to close)."""
    mem = mem or host.meminfo()
    free_for_vm = (mem["available"] - (host.HOST_RESERVE_GIB + host.QEMU_OVERHEAD_GIB) * host.GIB) // host.GIB
    return int(max(4, min(8, free_for_vm)))


class Wizard(Adw.Dialog):
    def __init__(self, win, taken, gpus, on_created):
        super().__init__(title=_("Nowa maszyna"), content_width=860, content_height=640)
        self.win = win
        self.taken = taken
        self.gpus = gpus
        self.on_created = on_created
        self.paths = {"installer": "", "disk": ""}

        g = Adw.PreferencesGroup(title=_("Nazwa i źródło"), description=_("Reims przygotuje OpenCore, dysk i sterowniki GPU sam. Licencja Apple "
                                               "dopuszcza maszyny wirtualne macOS tylko na sprzęcie Apple."))
        name = "macOS"
        i = 2
        while name in taken:
            name = f"macOS-{i}"
            i += 1
        self.r_name = Adw.EntryRow(title=_("Nazwa"), text=name)
        self.r_name.connect("changed", lambda *_a: self._validate())
        g.add(self.r_name)
        self.r_source = Adw.ComboRow(title=_("Skąd macOS"), model=Gtk.StringList.new(
            [_("Pobierz od Apple"), _("Mój obraz instalatora"), _("Dysk z macOS")]))
        self.r_source.connect("notify::selected", lambda *_a: self._mode())
        g.add(self.r_source)
        self.r_version = Adw.ComboRow(title=_("Wersja macOS"),
                                      model=Gtk.StringList.new([lab for _s, lab in reims.MACOS_VERSIONS]))
        g.add(self.r_version)
        self.r_offline = Adw.SwitchRow(title=_("Pełny instalator offline"),
                                       subtitle=_("{gb} GB zamiast ok. 1 GB; instaluje bez sieci").format(
                                           gb=reims.OFFLINE_GB))
        g.add(self.r_offline)
        self.r_inst = FileRow(_("Obraz instalatora"), _("wymagany"), lambda p: self._path("installer", p),
                              IMAGE_PATTERNS)
        g.add(self.r_inst)
        self.r_disk = FileRow(_("Dysk z macOS"), _("wymagany (.qcow2, .img, .vmdk, .vdi)"),
                              lambda p: self._path("disk", p),
                              ["*.qcow2", "*.img", "*.raw", "*.vmdk", "*.vdi", "*.vhd"])
        self.r_disk.set_subtitle(_("Zostanie skopiowany do katalogu maszyny; oryginał zostaje bez zmian"))
        g.add(self.r_disk)
        p_source = wide_page(g, max_width=760)

        g = Adw.PreferencesGroup(title=_("Procesor, pamięć, dysk"))
        threads = max(2, host.cpu_info()["threads"])
        self.r_cpus = Adw.SpinRow.new_with_range(2, threads, 1)
        self.r_cpus.set_title(_("Procesory (vCPU)"))
        self.r_cpus.set_value(min(4, threads))
        self.r_ram = Adw.SpinRow.new_with_range(2, host.max_vm_ram_gib(), 1)
        self.r_ram.set_title(_("Pamięć RAM (GiB)"))
        self.r_ram.set_value(default_ram_gib())
        self.r_ram.connect("notify::value", lambda *_a: self._validate())
        self.r_size = Adw.SpinRow.new_with_range(64, 2048, 16)
        self.r_size.set_title(_("Rozmiar dysku (GB)"))
        self.r_size.set_subtitle(_("Plik .qcow2 rośnie w miarę zapisu"))
        self.r_size.set_value(128)
        for r in (self.r_cpus, self.r_ram, self.r_size):
            g.add(r)
        g_other = Adw.PreferencesGroup(title=_("Inne"))
        self.r_audio = Adw.SwitchRow(title=_("Dźwięk"), active=True)
        self.r_net = Adw.SwitchRow(title=_("Sieć"), active=True)
        for r in (self.r_audio, self.r_net):
            g_other.add(r)
        p_hw = wide_page(g, g_other, max_width=760)

        g = Adw.PreferencesGroup(title=_("Grafika"))
        self.graphics = ["reims-vgpu", "vmware-svga"]
        self.r_graphics = Adw.ComboRow(title=_("Rodzaj grafiki"),
                                       model=Gtk.StringList.new(["Reims vGPU", "VMware SVGA"]))
        self.r_graphics.connect("notify::selected", lambda *_a: self._mode())
        self.r_gpu = Adw.ComboRow(title=_("Karta graficzna"), model=Gtk.StringList.new(
            [_("automatycznie")] + [reims.short_gpu(name) for _n, name, _p in gpus]))
        if gpus:
            self.r_gpu.set_selected(1)
        self.r_res = Adw.ComboRow(title=_("Rozdzielczość"), model=Gtk.StringList.new(list(reims.RESOLUTIONS)))
        self.r_res.set_selected(reims.RESOLUTIONS.index("1920x1080"))
        self.r_rate = Adw.ComboRow(title=_("Odświeżanie (Hz)"), model=Gtk.StringList.new(
            [_("auto") if r == "auto" else r for r in reims.REFRESH_RATES]))
        self.r_rate.set_selected(reims.REFRESH_RATES.index("60"))
        g.add(self.r_graphics)
        g.add(self.r_gpu)
        self.g_window = Adw.PreferencesGroup(title=_("Okno maszyny"))
        self.g_window.add(self.r_res)
        self.g_window.add(self.r_rate)
        p_disp = wide_page(g, self.g_window, max_width=760)

        self.tabs = Adw.ViewStack(vexpand=True)
        self.tabs.add_titled_with_icon(p_source, "source", _("Źródło"), "drive-optical-symbolic")
        self.tabs.add_titled_with_icon(p_hw, "hw", _("Sprzęt"), "computer-symbolic")
        self.tabs.add_titled_with_icon(p_disp, "display", _("Ekran"), "video-display-symbolic")

        # devices: given to the new VM right after it is made, before its first (always manual) start
        self.g_usb = Adw.PreferencesGroup(title=_("Urządzenia USB"),
                                          description=_("Zaznaczone urządzenia dostanie nowa maszyna. Należą do macOS, "
                                                        "gdy maszyna działa. Zmienisz to później w zakładce Urządzenia."))
        self.g_hdisk = Adw.PreferencesGroup(title=_("Całe dyski hosta"),
                                            description=_("Dysk dany maszynie jest dla macOS dyskiem SATA. Dysku, "
                                                          "którego używa Linux (zamontowanego, swap, LVM, LUKS), "
                                                          "nie da się dać — zapis z dwóch systemów zniszczyłby dane."))
        self.usb_rows = []                 # (row, usb id)
        self.disk_rows = []                # (row, disk path)
        self.wait_rows = []
        for g in (self.g_usb, self.g_hdisk):
            row = Adw.ActionRow(title=_("Sprawdzam…"))
            g.add(row)
            self.wait_rows.append((g, row))
        self.tabs.add_titled_with_icon(wide_page(self.g_usb, self.g_hdisk, max_width=760), "devices",
                                       _("Urządzenia"), "media-removable-symbolic")
        threading.Thread(target=self._read_devices, daemon=True).start()
        self.err = Gtk.Label(xalign=0, wrap=True, margin_start=24, margin_end=24, margin_bottom=14)
        self.err.add_css_class("warning")
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        page.append(self.tabs)
        page.append(self.err)

        head = Adw.HeaderBar(show_end_title_buttons=False, show_start_title_buttons=False)
        cancel = Gtk.Button(label=_("Anuluj"))
        cancel.connect("clicked", lambda *_a: self.close())
        self.b_create = Gtk.Button(label=_("Utwórz"))
        self.b_create.add_css_class("suggested-action")
        self.b_create.connect("clicked", self._create)
        head.pack_start(cancel)
        head.pack_end(self.b_create)
        head.set_title_widget(Adw.ViewSwitcher(stack=self.tabs, policy=Adw.ViewSwitcherPolicy.WIDE))
        tv = Adw.ToolbarView()
        tv.add_top_bar(head)
        tv.set_content(page)
        self.set_child(tv)
        self._mode()

    # ------------------------------------------------------------------
    def source(self):
        return SOURCES[self.r_source.get_selected()]

    def _path(self, key, p):
        self.paths[key] = p
        self._validate()

    def _mode(self):
        s = self.source()
        self.r_version.set_visible(s == "apple")
        self.r_offline.set_visible(s == "apple")
        self.r_inst.set_visible(s == "image")
        self.r_disk.set_visible(s == "disk")
        self.r_size.set_visible(s != "disk")
        vgpu = self.graphics[self.r_graphics.get_selected()] == "reims-vgpu"
        self.g_window.set_visible(vgpu)
        self.r_graphics.set_subtitle(_("Akceleracja GPU i Metal w macOS") if vgpu else
                                     _("Bez akceleracji, w oknie QEMU"))
        self._validate()

    def problems(self):
        out = []
        name = self.r_name.get_text().strip()
        if not reims.valid_name(name):
            out.append(_("Nazwa: litery, cyfry, spacja, kropka, myślnik lub podkreślnik (do 40 znaków)."))
        elif name in self.taken:
            out.append(_("Maszyna o tej nazwie już jest."))
        s = self.source()
        if s == "image" and not self.paths["installer"]:
            out.append(_("Wybierz obraz instalatora."))
        if s == "disk" and not self.paths["disk"]:
            out.append(_("Wybierz dysk z macOS."))
        return out

    def _validate(self):
        p = self.problems()
        self.err.set_label("\n".join("• " + x for x in p))
        self.err.set_visible(bool(p))
        self.b_create.set_sensitive(not p)

    def args(self):
        s = self.source()
        g = self.r_gpu.get_selected()
        return reims.create_args(
            self.r_name.get_text().strip(),
            macos=reims.MACOS_VERSIONS[self.r_version.get_selected()][0] if s == "apple" else "",
            offline=s == "apple" and self.r_offline.get_active(),
            installer=self.paths["installer"] if s == "image" else "",
            disk=self.paths["disk"] if s == "disk" else "",
            cpus=int(self.r_cpus.get_value()), memory_gib=int(self.r_ram.get_value()),
            disk_gb=int(self.r_size.get_value()),
            gpu=self.gpus[g - 1][0] if 0 < g <= len(self.gpus) else "",
            graphics=self.graphics[self.r_graphics.get_selected()],
            resolution=reims.RESOLUTIONS[self.r_res.get_selected()],
            refresh=reims.REFRESH_RATES[self.r_rate.get_selected()],
            audio=self.r_audio.get_active(), network=self.r_net.get_active())

    def device_args(self, name):
        """The reims-ctl commands that give the new VM the chosen USB devices and disks: [[args], ...]."""
        usb = [uid for row, uid in self.usb_rows if row.get_active()]
        disks = [path for row, path in self.disk_rows if row.get_active()]
        return reims.give_args(name, usb, disks)

    # ------------------------------------------------------------------ devices tab
    def _read_devices(self):
        rc_u, out_u = reims.run(["usb"], timeout=20)
        rc_d, out_d = reims.run(["disks"], timeout=20)
        GLib.idle_add(self._fill_devices, reims.parse_usb(out_u) if rc_u == 0 else None, out_u,
                      reims.parse_disks(out_d) if rc_d == 0 else None, out_d)

    def _fill_devices(self, usb, out_u, disks, out_d):
        for g, row in self.wait_rows:
            g.remove(row)
        self.wait_rows = []
        if usb is None:
            self.g_usb.add(Adw.ActionRow(title=_("Nie udało się odczytać urządzeń USB"), subtitle=out_u[:300],
                                         subtitle_lines=4))
        elif not usb:
            self.g_usb.add(Adw.ActionRow(title=_("Brak urządzeń USB do dania maszynie")))
        for dev in usb or []:
            sub = dev["id"] + (" · " + dev["notes"] if dev["notes"] else "")
            if reims.usb_is_input(dev):
                sub += " · " + _("klawiatura/mysz — host jej nie użyje, gdy maszyna działa")
            row = Adw.SwitchRow(title=GLib.markup_escape_text(dev["name"]), subtitle=GLib.markup_escape_text(sub),
                                subtitle_lines=3)
            self.g_usb.add(row)
            self.usb_rows.append((row, dev["id"]))
        if disks is None:
            self.g_hdisk.add(Adw.ActionRow(title=_("Nie udało się odczytać dysków"), subtitle=out_d[:300],
                                           subtitle_lines=4))
        elif not disks:
            self.g_hdisk.add(Adw.ActionRow(title=_("Brak dysków")))
        for dk in disks or []:
            row = Adw.SwitchRow(title=GLib.markup_escape_text(dk["name"]),
                                subtitle=GLib.markup_escape_text(dk["path"] + (" · " + dk["notes"] if dk["notes"] else "")),
                                subtitle_lines=3, sensitive=dk["usable"])
            self.g_hdisk.add(row)
            self.disk_rows.append((row, dk["path"]))
        return False

    # ------------------------------------------------------------------
    def _create(self, *_a):
        if self.problems():
            return
        if self.source() == "apple":
            label = reims.MACOS_VERSIONS[self.r_version.get_selected()][1]
            size = (_("{gb} GB").format(gb=reims.OFFLINE_GB) if self.r_offline.get_active()
                    else _("ok. 1 GB (obraz odzyskiwania; resztę macOS pobierze instalator)"))
            d = Adw.AlertDialog(
                heading=_("Pobrać {label} od Apple?").format(label=label),
                body=_("reims-ctl pobierze instalator z serwerów Apple: {size}. Pobrany plik zostaje w "
                       "~/.local/share/reims-ctl/installers dla kolejnych maszyn (usuniesz go w „Sprawdzenie "
                       "hosta”).\n\nLicencja Apple dopuszcza maszyny wirtualne macOS tylko na sprzęcie Apple.").format(
                    size=size))
            d.add_response("cancel", _("Anuluj"))
            d.add_response("go", _("Pobierz i utwórz"))
            d.set_response_appearance("go", Adw.ResponseAppearance.SUGGESTED)
            d.connect("response", lambda _d, r: r == "go" and self._run())
            d.present(self)
            return
        self._run()

    def _run(self):
        name = self.r_name.get_text().strip()
        args = self.args()
        give = self.device_args(name)
        win = self.win
        self.close()

        def gave(failed):
            self.on_created(name)
            if failed:
                alert(win, _("Nie wszystkie urządzenia przypisano"),
                      _("Maszyna jest utworzona, ale reims-ctl odmówił części urządzeń. Popraw to w zakładce "
                        "Urządzenia.") + "\n\n" + "\n\n".join(failed))
            return False

        def give_devices():
            failed = []
            for a in give:
                rc, out = reims.run(a, timeout=60)
                if rc != 0:
                    failed.append(reims.pretty(a) + "\n" + out)
            GLib.idle_add(gave, failed)

        def done(ok, _out):
            if ok:
                # never --start: the new VM stays stopped; its devices first, then the user starts it
                threading.Thread(target=give_devices, daemon=True).start()
            else:
                win._poll(first=True)
        TaskDialog(self.win, _("Tworzę {name}").format(name=name), args, on_done=done)

