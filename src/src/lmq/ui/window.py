"""Main window: the Reims VM list on the left; the chosen VM, or the host check, on the right.
Every change goes through reims-ctl; the window reads `list --json` and each vm.toml."""
import os
import threading
import time

from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango

from .. import APP_ID, APP_NAME, host, reims
from ..i18n import _
from ..terminal import open_in_terminal
from .common import IMAGE_PATTERNS, alert, button_box, chip, set_chip, state_chip_args, wide_page
from .task import TaskDialog

REFRESH_MS = 3000
GIB = host.GIB


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=APP_NAME, default_width=1080, default_height=780)
        self.set_size_request(760, 520)
        self.ctl = reims.binary()
        self.vms = []                 # list --json entries
        self.current = None           # name of the chosen VM
        self.cfg = {}                 # its summary as loaded
        self.gpus = []
        self._loading = False
        self._polling = False

        # ---- sidebar
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.list.add_css_class("navigation-sidebar")
        self.list.connect("row-selected", self._on_select)
        self.b_add = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=_("Nowa maszyna"))
        self.b_add.connect("clicked", lambda *_: self.new_vm())
        b_host = Gtk.Button(icon_name="emblem-system-symbolic", tooltip_text=_("Sprawdzenie hosta"))
        b_host.connect("clicked", lambda *_: self.show_host())
        menu = Gtk.Builder.new_from_string(_MENU.format(prefs=_("Ustawienia"), about=_("O programie"),
                                                        quit=_("Zakończ")), -1).get_object("menu")
        sb_head = Adw.HeaderBar()
        sb_head.pack_start(self.b_add)
        sb_head.pack_start(b_host)
        sb_head.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu, tooltip_text=_("Menu")))
        sb_head.set_title_widget(Adw.WindowTitle(title=_("Maszyny")))
        brand = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_start=14, margin_end=14, margin_bottom=10)
        brand.add_css_class("lmq-foot")
        b1 = Gtk.Label(label=APP_NAME, xalign=0)
        b1.add_css_class("lmq-brand")
        b2 = Gtk.Label(label="JGu Linux Apps · Reims vGPU", xalign=0)
        b2.add_css_class("dim-label")
        brand.append(b1)
        brand.append(b2)
        sb_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        sc = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        sc.set_child(self.list)
        sb_box.append(sc)
        sb_box.append(brand)
        sb_view = Adw.ToolbarView()
        sb_view.add_top_bar(sb_head)
        sb_view.set_content(sb_box)

        # ---- content
        self.title = Adw.WindowTitle(title=APP_NAME)
        c_head = Adw.HeaderBar()
        c_head.set_title_widget(self.title)
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.stack.add_named(self._missing_page(), "missing")
        self.stack.add_named(self._empty_page(), "empty")
        self.stack.add_named(self._vm_page(), "vm")
        self.stack.add_named(self._host_page(), "host")
        c_view = Adw.ToolbarView()
        c_view.add_top_bar(c_head)
        c_view.set_content(self.stack)

        self.split = Adw.NavigationSplitView(min_sidebar_width=230, max_sidebar_width=300)
        self.split.set_sidebar(Adw.NavigationPage(title=_("Maszyny"), child=sb_view))
        self.split.set_content(Adw.NavigationPage(title=APP_NAME, child=c_view))
        self.toast = Adw.ToastOverlay(child=self.split)
        self.set_content(self.toast)

        # a narrow window: tab labels go under their icons, so all six tabs keep their full names
        bp = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 1200sp"))
        for sw in (self.switcher, self.host_switcher):
            bp.add_setter(sw, "policy", Adw.ViewSwitcherPolicy.NARROW)
        self.add_breakpoint(bp)

        if not self.ctl:
            self.b_add.set_sensitive(False)
            self.stack.set_visible_child_name("missing")
        else:
            self._load_gpus()
            self._poll(first=True)
        GLib.timeout_add(REFRESH_MS, self._tick)

    def toast_msg(self, text):
        self.toast.add_toast(Adw.Toast(title=text))

    # ================================================================== static pages
    def _missing_page(self):
        page = Adw.StatusPage(icon_name="dialog-warning-symbolic", title=_("Brak reims-ctl"),
                              description=_("Ta aplikacja jest nakładką na Reims vGPU (reims-ctl), który tworzy i "
                                            "uruchamia maszyny macOS z akceleracją GPU. Zainstaluj go w terminalu, "
                                            "potem kliknij „Sprawdź ponownie”.") +
                              "\n\n" + _("Licencja Apple dopuszcza maszyny wirtualne macOS tylko na sprzęcie Apple."))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, halign=Gtk.Align.CENTER)
        cmd = Gtk.Label(label=reims.INSTALL_CMD, wrap=True, selectable=True, max_width_chars=70)
        cmd.add_css_class("lmq-mono")
        cmd.add_css_class("card")
        cmd.add_css_class("lmq-cmd")
        row = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        copy = Gtk.Button(label=_("Kopiuj polecenie"))
        copy.add_css_class("pill")
        copy.connect("clicked", lambda *_a: self._copy(reims.INSTALL_CMD))
        again = Gtk.Button(label=_("Sprawdź ponownie"))
        again.add_css_class("pill")
        again.add_css_class("suggested-action")
        again.connect("clicked", self._recheck_install)
        row.append(copy)
        row.append(again)
        box.append(cmd)
        box.append(row)
        page.set_child(box)
        return page

    def _recheck_install(self, *_a):
        self.ctl = reims.binary()
        if not self.ctl:
            self.toast_msg(_("Nadal nie widzę reims-ctl"))
            return
        self.b_add.set_sensitive(True)
        self._load_gpus()
        self._poll(first=True)

    def _empty_page(self):
        cpu = host.cpu_info()
        mem = host.meminfo()
        body = (_("Utwórz pierwszą maszynę macOS. Reims pobierze instalator od Apple albo użyje Twojego obrazu, "
                  "przygotuje OpenCore i dysk.") +
                "\n\n" + f"{cpu['model'] or 'CPU'} · {cpu['threads']} " + _("wątków") +
                f" · {mem['total'] / GIB:.0f} GiB RAM" +
                "\n\n" + _("Licencja Apple dopuszcza maszyny wirtualne macOS tylko na sprzęcie Apple."))
        page = Adw.StatusPage(icon_name="computer-symbolic", title=_("Brak maszyn"), description=body)
        btn = Gtk.Button(label=_("Nowa maszyna"), halign=Gtk.Align.CENTER)
        btn.add_css_class("suggested-action")
        btn.add_css_class("pill")
        btn.connect("clicked", lambda *_: self.new_vm())
        page.set_child(btn)
        return page

    # ================================================================== host page
    def _host_page(self):
        """Host check in three tabs: reims-ctl doctor, GPUs and memory, downloaded installers."""
        self.g_doctor = Adw.PreferencesGroup(title=_("Wynik „reims-ctl doctor”"),
                                             description=_("Polecenia z sudo wpisujesz sam w terminalu; przycisk "
                                                           "obok kopiuje je."))
        again = Gtk.Button(label=_("Sprawdź ponownie"))
        again.add_css_class("pill")
        again.connect("clicked", lambda *_a: self._run_doctor())
        upd = Gtk.Button(label=_("Aktualizuj reims-ctl…"),
                         tooltip_text=_("reims-ctl update w terminalu: pobiera i buduje nową wersję Reims"))
        upd.add_css_class("pill")
        upd.connect("clicked", self._update_reims)
        again = button_box(again, upd)
        self.doctor_rows = []

        self.g_gpus = Adw.PreferencesGroup(title=_("Karty graficzne"),
                                           description=_("GPU, które można dać maszynie (reims-ctl gpus)."))
        self.gpu_rows = []
        g = Adw.PreferencesGroup(title=_("Pamięć"))
        self.r_hostmem = Adw.ActionRow(title=_("Wolna pamięć"), subtitle_lines=3)
        g.add(self.r_hostmem)

        self.g_down = Adw.PreferencesGroup(title=_("Pobrane instalatory"),
                                           description=_("Instalatory macOS pobrane od Apple dla nowych maszyn."))
        self.down_rows = []

        tabs = Adw.ViewStack(vexpand=True)
        tabs.add_titled_with_icon(wide_page(again, self.g_doctor), "doctor", _("Diagnoza"),
                                  "emblem-system-symbolic")
        tabs.add_titled_with_icon(wide_page(self.g_gpus, g), "gpus", _("GPU i pamięć"), "video-display-symbolic")
        tabs.add_titled_with_icon(wide_page(self.g_down), "downloads", _("Pobrane"), "folder-download-symbolic")
        self.host_switcher = Adw.ViewSwitcher(stack=tabs, policy=Adw.ViewSwitcherPolicy.WIDE,
                                              halign=Gtk.Align.CENTER, margin_top=14, margin_bottom=2)
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        page.append(self.host_switcher)
        page.append(tabs)
        return page

    def show_host(self):
        self.list.unselect_all()
        self.current = None
        self.stack.set_visible_child_name("host" if self.ctl else "missing")
        self.title.set_title(_("Sprawdzenie hosta"))
        self.split.set_show_content(True)
        if self.ctl:
            self._run_doctor()
            self._fill_gpus_group()
            self._fill_downloads()
        mem = host.meminfo()
        others = host.running_vms()
        txt = _("Dostępne {a:.1f} z {t:.1f} GiB. Dla systemu zawsze zostaje {r} GiB.").format(
            a=mem["available"] / GIB, t=mem["total"] / GIB, r=host.HOST_RESERVE_GIB)
        if others:
            txt += "\n" + _("Działają maszyny QEMU: {names}.").format(names=", ".join(o["name"] for o in others))
        self.r_hostmem.set_subtitle(txt)

    def _run_doctor(self):
        for r in self.doctor_rows:
            self.g_doctor.remove(r)
        wait = Adw.ActionRow(title=_("Sprawdzam…"))
        self.g_doctor.add(wait)
        self.doctor_rows = [wait]

        def work():
            rc, out = reims.run(["doctor"], timeout=90, ctl=self.ctl)
            GLib.idle_add(done, rc, out)

        def done(rc, out):
            for r in self.doctor_rows:
                self.g_doctor.remove(r)
            self.doctor_rows = []
            checks = reims.parse_doctor(out)
            if not checks:
                checks = [(rc == 0, "reims-ctl doctor", out or str(rc))]
            for ok, what, detail in checks:
                row = Adw.ActionRow(title=what, subtitle=GLib.markup_escape_text(detail), subtitle_lines=4)
                row.set_subtitle_selectable(True)
                ic = Gtk.Image(icon_name="object-select-symbolic" if ok else "dialog-warning-symbolic")
                ic.add_css_class("success" if ok else "error")
                row.add_prefix(ic)
                if "sudo " in detail:
                    cmd = detail[detail.index("sudo "):].split(",")[0].strip()
                    b = Gtk.Button(icon_name="edit-copy-symbolic", tooltip_text=_("Kopiuj polecenie"),
                                   valign=Gtk.Align.CENTER)
                    b.add_css_class("flat")
                    b.connect("clicked", lambda _b, c=cmd: self._copy(c))
                    row.add_suffix(b)
                self.g_doctor.add(row)
                self.doctor_rows.append(row)
            return False

        threading.Thread(target=work, daemon=True).start()

    def _load_gpus(self):
        rc, out = reims.run(["gpus"], timeout=30, ctl=self.ctl)
        self.gpus = reims.parse_gpus(out) if rc == 0 else []

    def _fill_gpus_group(self):
        for r in self.gpu_rows:
            self.g_gpus.remove(r)
        self.gpu_rows = []
        for n, name, pci in self.gpus or [(0, _("Nie znaleziono GPU"), "")]:
            row = Adw.ActionRow(title=f"{n}. {name}" if n else name, subtitle=pci)
            self.g_gpus.add(row)
            self.gpu_rows.append(row)

    def _fill_downloads(self):
        for r in self.down_rows:
            self.g_down.remove(r)
        self.down_rows = []
        rc, out = reims.run(["downloads"], timeout=20, ctl=self.ctl)
        items = []
        for line in out.splitlines()[1:]:
            parts = line.split(None, 3)
            if len(parts) >= 3 and parts[0] != "NAME" and ("MB" in line or "GB" in line) and " in " not in line:
                items.append((parts[0], " ".join(parts[1:3]), parts[3] if len(parts) > 3 else ""))
        if not items:
            row = Adw.ActionRow(title=_("Nic nie pobrano"))
            self.g_down.add(row)
            self.down_rows.append(row)
        for name, size, what in items:
            row = Adw.ActionRow(title=what or name, subtitle=f"{name} · {size}")
            b = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=_("Usuń"), valign=Gtk.Align.CENTER)
            b.add_css_class("flat")
            b.connect("clicked", lambda _b, n=name, s=size: self._delete_download(n, s))
            row.add_suffix(b)
            self.g_down.add(row)
            self.down_rows.append(row)

    def _delete_download(self, name, size):
        d = Adw.AlertDialog(heading=_("Usunąć {name}?").format(name=name),
                            body=_("Zwolni {size}. Kolejna maszyna z tym macOS pobierze go od nowa.").format(size=size))
        d.add_response("cancel", _("Anuluj"))
        d.add_response("del", _("Usuń"))
        d.set_response_appearance("del", Adw.ResponseAppearance.DESTRUCTIVE)

        def resp(_d, r):
            if r != "del":
                return
            rc, out = reims.run(["downloads", "delete", name, "--yes"], ctl=self.ctl)
            if rc != 0:
                alert(self, _("Nie udało się"), out)
            self._fill_downloads()
        d.connect("response", resp)
        d.present(self)

    # ================================================================== VM page
    def _vm_page(self):
        """The chosen VM: a status card that always shows, then tabs for the settings."""
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)

        # unsaved-changes banner, visible on every tab
        self.banner = Adw.Banner(title=_("Masz niezapisane zmiany ustawień."), button_label=_("Zapisz zmiany"))
        self.banner.connect("button-clicked", self._apply)
        outer.append(self.banner)

        # status card
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card.add_css_class("card")
        card.add_css_class("lmq-card")
        top = Gtk.Box(spacing=10)
        self.name_lab = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
        self.name_lab.add_css_class("lmq-title")
        self.state_chip = chip("", "off")
        top.append(self.name_lab)
        top.append(self.state_chip)
        card.append(top)
        self.facts_lab = Gtk.Label(xalign=0, wrap=True)
        card.append(self.facts_lab)
        self.mem_lab = Gtk.Label(xalign=0, wrap=True)
        self.mem_lab.add_css_class("dim-label")
        card.append(self.mem_lab)
        self.why_lab = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.why_lab.add_css_class("warning")
        card.append(self.why_lab)
        start_menu = Gio.Menu()
        start_menu.append(_("Uruchom bez okna"), "win.start-headless")
        self.b_start = Adw.SplitButton(label=_("Uruchom"), menu_model=start_menu,
                                       dropdown_tooltip=_("Inne sposoby startu"))
        self.b_start.add_css_class("suggested-action")
        self.b_start.connect("clicked", self._start)
        a = Gio.SimpleAction.new("start-headless", None)
        a.connect("activate", lambda *_a: self._start(headless=True))
        self.add_action(a)
        self.a_headless = a
        self.b_view = Gtk.Button(label=_("Pokaż w terminalu"),
                                 tooltip_text=_("Ekran maszyny bez okna w terminalu (reims-ctl view); Ctrl-] rozłącza"))
        self.b_view.connect("clicked", self._view)
        self.b_stop = Gtk.Button(label=_("Wyłącz"), tooltip_text=_("Zamyka macOS jak z menu Apple; po czasie "
                                                                     "oczekiwania wyłącza maszynę"))
        self.b_stop.connect("clicked", self._stop)
        self.b_force = Gtk.Button(label=_("Wymuś zatrzymanie"),
                                  tooltip_text=_("Kończy maszynę od razu, jak wyjęcie wtyczki"))
        self.b_force.add_css_class("destructive-action")
        self.b_force.connect("clicked", self._force)
        self.b_resume = Gtk.Button(label=_("Wznów"), tooltip_text=_("Po zwolnieniu miejsca na dysku hosta"))
        self.b_resume.connect("clicked", self._resume)
        self.b_delete = Gtk.Button(label=_("Usuń maszynę…"), tooltip_text=_("Można zostawić pliki na dysku"))
        self.b_delete.add_css_class("destructive-action")
        self.b_delete.connect("clicked", self._remove)
        for b in (self.b_stop, self.b_force, self.b_resume, self.b_delete, self.b_view):
            b.add_css_class("pill")
        # start progress: what reims-ctl start is doing, then macOS loading in its window
        self.prog_box = Gtk.Box(spacing=10, visible=False)
        self.prog_spin = Adw.Spinner()
        self.prog_lab = Gtk.Label(xalign=0, hexpand=True, wrap=True)
        self.prog_time = Gtk.Label()
        self.prog_time.add_css_class("dim-label")
        self.prog_time.add_css_class("numeric")
        self.prog_box.append(self.prog_spin)
        self.prog_box.append(self.prog_lab)
        self.prog_box.append(self.prog_time)
        self.starting = None          # {name, t0, phase} while a start is followed
        card.append(self.prog_box)
        card.append(button_box(self.b_start, self.b_stop, self.b_force, self.b_resume, self.b_view, self.b_delete))
        card_clamp = Adw.Clamp(maximum_size=980, tightening_threshold=780, child=card,
                               margin_top=16, margin_start=18, margin_end=18)
        outer.append(card_clamp)

        # tabs
        self.tabs = Adw.ViewStack(vexpand=True)
        self.switcher = Adw.ViewSwitcher(stack=self.tabs, policy=Adw.ViewSwitcherPolicy.WIDE,
                                         halign=Gtk.Align.CENTER, margin_top=14, margin_bottom=2)
        outer.append(self.switcher)
        outer.append(self.tabs)

        # -- Hardware
        g = Adw.PreferencesGroup(title=_("Procesor i pamięć"),
                                 description=_("Zmiany działają od następnego startu. Można je zmieniać, gdy maszyna "
                                               "jest wyłączona."))
        threads = max(2, host.cpu_info()["threads"])
        self.r_cpus = Adw.SpinRow.new_with_range(1, threads, 1)
        self.r_cpus.set_title(_("Procesory (vCPU)"))
        self.r_cpus.set_subtitle(_("Host ma {n} wątków").format(n=threads))
        max_ram = host.max_vm_ram_gib()
        self.r_ram = Adw.SpinRow.new_with_range(2, max_ram, 1)
        self.r_ram.set_title(_("Pamięć RAM (GiB)"))
        self.r_ram.set_subtitle(_("Dla systemu zawsze zostaje {r} GiB, a QEMU bierze ok. {q} GiB więcej").format(
            r=host.HOST_RESERVE_GIB, q=host.QEMU_OVERHEAD_GIB))
        g.add(self.r_cpus)
        g.add(self.r_ram)
        g2 = Adw.PreferencesGroup(title=_("Dźwięk i sieć"))
        self.r_audio = Adw.SwitchRow(title=_("Dźwięk"), subtitle=_("Głośnik i mikrofon przez PipeWire"))
        self.r_net = Adw.SwitchRow(title=_("Sieć"), subtitle=_("NAT przez hosta"))
        self.r_ssh = Adw.SpinRow.new_with_range(0, 65535, 1)
        self.r_ssh.set_title(_("Port SSH na hoście"))
        self.r_ssh.set_subtitle(_("127.0.0.1:port → SSH w macOS (Zdalne logowanie); 0 = wyłączone"))
        g2.add(self.r_audio)
        g2.add(self.r_net)
        g2.add(self.r_ssh)
        self.g_fwd = Adw.PreferencesGroup(title=_("Przekierowania portów"),
                                          description=_("Usługa z macOS dostępna na porcie hosta, np. udostępnianie "
                                                        "plików (445) albo serwer WWW. Zmiany działają od następnego "
                                                        "startu."))
        self.b_fwd_add = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=_("Dodaj przekierowanie"),
                                    valign=Gtk.Align.CENTER)
        self.b_fwd_add.add_css_class("flat")
        self.b_fwd_add.connect("clicked", self._fwd_add)
        self.g_fwd.set_header_suffix(self.b_fwd_add)
        self.fwd_rows = []
        self.tabs.add_titled_with_icon(wide_page(g, g2, self.g_fwd), "hw", _("Sprzęt"), "computer-symbolic")

        # -- Display
        g = Adw.PreferencesGroup(title=_("Grafika"))
        self.graphics = ["reims-vgpu", "vmware-svga"]
        self.r_graphics = Adw.ComboRow(title=_("Rodzaj grafiki"),
                                       model=Gtk.StringList.new(["Reims vGPU", "VMware SVGA"]))
        self.r_gpu = Adw.ComboRow(title=_("Karta graficzna"))
        g.add(self.r_graphics)
        g.add(self.r_gpu)
        self.g_window = Adw.PreferencesGroup(title=_("Okno maszyny"))
        self.r_res = Adw.ComboRow(title=_("Rozdzielczość"))
        self.r_rate = Adw.ComboRow(title=_("Odświeżanie (Hz)"),
                                   model=Gtk.StringList.new([_("auto") if r == "auto" else r
                                                             for r in reims.REFRESH_RATES]))
        self.r_border = Adw.SwitchRow(title=_("Pełny ekran bez ramki"))
        self.r_displays = Adw.SpinRow.new_with_range(1, 4, 1)
        self.r_displays.set_title(_("Liczba ekranów"))
        self.r_displays.set_subtitle(_("Każdy ekran macOS we własnym oknie"))
        for r in (self.r_displays, self.r_res, self.r_rate, self.r_border):
            self.g_window.add(r)
        g_in = Adw.PreferencesGroup(title=_("Klawiatura i mysz"),
                                    description=_("Gdy okno maszyny jest aktywne, klawiatura (także Super i Alt+Tab) "
                                                  "trafia do macOS. Mysz nie jest więziona: wystarczy wyjechać nią "
                                                  "z okna."))
        for title, sub in ((_("Ctrl+Alt+Super"), _("oddaje skróty systemowi, aż znów klikniesz okno maszyny")),
                           (_("Super"), _("to klawisz ⌘ w macOS")),
                           (_("Nic nie reaguje?"), _("Najczęściej brakuje pamięci i host używa swapu: zmniejsz RAM "
                                                    "maszyny w zakładce Sprzęt albo zamknij inne programy. Ekran "
                                                    "postępu instalacji macOS też nie reaguje na mysz — trzeba "
                                                    "poczekać.")),):
            row = Adw.ActionRow(title=title, subtitle=sub, subtitle_lines=4)
            g_in.add(row)
        self.tabs.add_titled_with_icon(wide_page(g, self.g_window, g_in), "display", _("Ekran"),
                                       "video-display-symbolic")
        self.edit_rows = (self.r_cpus, self.r_ram, self.r_graphics, self.r_gpu, self.r_res, self.r_rate,
                          self.r_border, self.r_audio, self.r_net, self.r_displays, self.r_ssh)
        for r in self.edit_rows:
            r.connect("notify::value" if isinstance(r, Adw.SpinRow) else
                      "notify::selected" if isinstance(r, Adw.ComboRow) else "notify::active", self._edited)

        # -- Devices: the host's USB devices and whole disks
        self.g_usb = Adw.PreferencesGroup(title=_("Urządzenia USB"),
                                          description=_("Urządzenie dane maszynie należy do macOS, gdy maszyna działa, "
                                                        "i wraca do hosta po jej zatrzymaniu. Działa też w trakcie "
                                                        "pracy maszyny."))
        b_dev_refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=_("Odśwież"),
                                   valign=Gtk.Align.CENTER)
        b_dev_refresh.add_css_class("flat")
        b_dev_refresh.connect("clicked", lambda *_a: self._fill_devices())
        self.g_usb.set_header_suffix(b_dev_refresh)
        self.g_hdisk = Adw.PreferencesGroup(title=_("Całe dyski hosta"),
                                            description=_("Dysk dany maszynie jest dla macOS dyskiem SATA. Dysku, "
                                                          "którego używa Linux (zamontowanego, swap, LVM, LUKS), "
                                                          "nie da się dać — zapis z dwóch systemów zniszczyłby dane."))
        self.dev_rows = []
        # The shared folder: a host folder macOS mounts (virtio-9p)
        self.g_share = Adw.PreferencesGroup(title=_("Wspólny folder"),
                                            description=_("Folder z Linuksa widoczny w macOS. Zmiany działają od "
                                                          "następnego startu maszyny. W macOS konfigurujesz go "
                                                          "raz, potem podłącza się sam."))
        self.r_share = Adw.ActionRow(title=_("Folder na Linuksie"), subtitle_lines=2)
        b_pick = Gtk.Button(label=_("Wybierz…"), valign=Gtk.Align.CENTER)
        b_pick.connect("clicked", self._share_pick)
        self.b_share_open = Gtk.Button(icon_name="folder-open-symbolic", tooltip_text=_("Otwórz folder"),
                                       valign=Gtk.Align.CENTER)
        self.b_share_open.add_css_class("flat")
        self.b_share_open.connect("clicked", self._share_open)
        self.b_share_off = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=_("Przestań udostępniać"),
                                      valign=Gtk.Align.CENTER)
        self.b_share_off.add_css_class("flat")
        self.b_share_off.connect("clicked", lambda *_a: self._share_set(None))
        for b in (self.b_share_open, self.b_share_off, b_pick):
            self.r_share.add_suffix(b)
        self.r_share_mode = Adw.ComboRow(title=_("Dostęp z macOS"),
                                         model=Gtk.StringList.new([_("Odczyt i zapis"), _("Tylko odczyt")]))
        self.r_share_mode.connect("notify::selected", self._share_mode)
        self.r_share_cmd = Adw.ActionRow(title=_("Jeden raz w Terminalu macOS"), subtitle_selectable=True,
                                         subtitle=GLib.markup_escape_text(reims.SHARE_CMD),
                                         tooltip_text=_("Potem folder podłącza się sam przy każdym starcie macOS"))
        b_copy = Gtk.Button(icon_name="edit-copy-symbolic", tooltip_text=_("Kopiuj"), valign=Gtk.Align.CENTER)
        b_copy.add_css_class("flat")
        b_copy.connect("clicked", lambda *_a: self._copy(reims.SHARE_CMD))
        self.r_share_cmd.add_suffix(b_copy)
        for r in (self.r_share, self.r_share_mode, self.r_share_cmd):
            self.g_share.add(r)
        self.tabs.add_titled_with_icon(wide_page(self.g_share, self.g_usb, self.g_hdisk), "devices", _("Urządzenia"),
                                       "media-removable-symbolic")

        # -- Disk and installer
        g = Adw.PreferencesGroup(title=_("Dysk systemowy"))
        self.r_disk = Adw.ActionRow(title=_("Plik dysku"), subtitle_lines=3)
        self.r_disk.set_subtitle_selectable(True)
        self.r_folder = Adw.ActionRow(title=_("Katalog maszyny"), subtitle_lines=3, activatable=True)
        self.r_folder.add_suffix(Gtk.Image(icon_name="folder-open-symbolic"))
        self.r_folder.connect("activated", self._open_folder)
        g.add(self.r_disk)
        g.add(self.r_folder)
        gi_ = Adw.PreferencesGroup(title=_("Instalator"),
                                   description=_("ISO, DMG lub IMG; DMG zostanie zamieniony na obraz w katalogu "
                                                 "maszyny. Po instalacji macOS wysuń go, aby maszyna startowała "
                                                 "od razu z dysku."))
        self.r_inst = Adw.ActionRow(title=_("Obecny instalator"), subtitle_lines=3)
        self.r_inst.set_subtitle_selectable(True)
        gi_.add(self.r_inst)
        self.b_insert = Gtk.Button(label=_("Wybierz obraz…"))
        self.b_insert.connect("clicked", self._insert)
        self.b_eject = Gtk.Button(label=_("Wysuń instalator"))
        self.b_eject.connect("clicked", self._eject)
        for b in (self.b_insert, self.b_eject):
            b.add_css_class("pill")
        ins_btns = button_box(self.b_insert, self.b_eject)
        ins_btns.set_margin_top(12)
        gi_.add(ins_btns)
        self.tabs.add_titled_with_icon(wide_page(g, gi_), "disk", _("Dysk"), "drive-harddisk-symbolic")

        # -- Snapshots
        self.g_snap = Adw.PreferencesGroup(title=_("Migawki"),
                                           description=_("Zapisują dysk, zmienne firmware i ustawienia wyłączonej "
                                                         "maszyny. Przywrócenie cofa wszystko, co zmieniło się potem."))
        self.snap_rows = []
        self.b_snap = Gtk.Button(label=_("Zapisz migawkę…"), halign=Gtk.Align.START)
        self.b_snap.add_css_class("pill")
        self.b_snap.add_css_class("suggested-action")
        self.b_snap.connect("clicked", self._snap_take)
        self.tabs.add_titled_with_icon(wide_page(self.b_snap, self.g_snap), "snap", _("Migawki"),
                                       "document-save-symbolic")

        # -- Log
        self.log_view = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR,
                                     cursor_visible=False, top_margin=8, bottom_margin=8, left_margin=10,
                                     right_margin=10)
        self.log_view.add_css_class("lmq-mono")
        sc = Gtk.ScrolledWindow(vexpand=True, min_content_height=300)
        sc.add_css_class("card")
        sc.set_child(self.log_view)
        log_btns = []
        for label, serial in ((_("Log QEMU"), False), (_("Konsola szeregowa"), True)):
            b = Gtk.Button(label=label)
            b.add_css_class("pill")
            b.connect("clicked", lambda _b, s=serial: self._load_log(s))
            log_btns.append(b)
        log_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=18, margin_bottom=18,
                          margin_start=18, margin_end=18)
        log_box.append(button_box(*log_btns))
        log_box.append(sc)
        self.tabs.add_titled_with_icon(log_box, "log", _("Log"), "utilities-terminal-symbolic")
        self.tabs.connect("notify::visible-child-name", self._tab_changed)

        # -- More
        g = Adw.PreferencesGroup(title=_("Skrót"))
        self.r_shortcut = Adw.SwitchRow(title=_("Ikona w menu aplikacji GNOME"),
                                        subtitle=_("Uruchamia tę maszynę jednym kliknięciem, bez otwierania tej aplikacji"))
        self.r_shortcut.connect("notify::active", self._shortcut_toggled)
        g.add(self.r_shortcut)
        gh = Adw.PreferencesGroup(title=_("Pomoc i naprawa"))
        self.r_report = Adw.ActionRow(title=_("Raport błędu"), activatable=True,
                                      subtitle=_("Pakuje logi, ustawienia i dane hosta do ZIP w Pobranych, do zgłoszenia "
                                                 "w reims-vgpu"))
        self.r_report.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        self.r_report.connect("activated", self._report)
        self.r_opencore = Adw.ActionRow(title=_("Odśwież OpenCore"), activatable=True,
                                        subtitle=_("Tworzy obraz OpenCore z zainstalowanej wersji Reims, z tym samym "
                                                   "„Makiem” (po aktualizacji reims-ctl). Tylko gdy maszyna jest "
                                                   "wyłączona."))
        self.r_opencore.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        self.r_opencore.connect("activated", self._update_opencore)
        gh.add(self.r_report)
        gh.add(self.r_opencore)
        gd = Adw.PreferencesGroup(title=_("Usuwanie"),
                                  description=_("Można wybrać, czy zostawić pliki maszyny na dysku."))
        self.b_remove = Gtk.Button(label=_("Usuń maszynę…"), halign=Gtk.Align.START)
        self.b_remove.add_css_class("destructive-action")
        self.b_remove.add_css_class("pill")
        self.b_remove.connect("clicked", self._remove)
        gd.add(self.b_remove)
        self.tabs.add_titled_with_icon(wide_page(g, gh, gd), "more", _("Więcej"), "view-more-symbolic")
        return outer

    def _tab_changed(self, *_a):
        if self.tabs.get_visible_child_name() == "devices" and self.current:
            self._fill_devices()
        if self.tabs.get_visible_child_name() == "log" and self.current:
            buf = self.log_view.get_buffer()
            if not buf.get_char_count():
                self._load_log(False)

    # ================================================================== list + polling
    def _poll(self, first=False, select=None):
        """Reads `list --json` in a thread; fills or updates the sidebar when it answers."""
        if self._polling or not self.ctl:
            return
        self._polling = True

        def work():
            vms = reims.list_vms(reims.run(["list", "--json"], timeout=15, ctl=self.ctl)[1])
            GLib.idle_add(done, vms)

        def done(vms):
            self._polling = False
            names_before = [v["name"] for v in self.vms]
            self.vms = vms
            if first or select or names_before != [v["name"] for v in vms]:
                self._fill_list(select)
            else:
                self._update_chips()
                if self.current:
                    self._refresh_state()
            return False

        threading.Thread(target=work, daemon=True).start()

    def _tick(self):
        self._poll()
        return True

    def _entry(self, name=None):
        name = name or self.current
        return next((v for v in self.vms if v["name"] == name), None)

    def _fill_list(self, select=None):
        while (row := self.list.get_first_child()) is not None:
            self.list.remove(row)
        want = select or self.current
        sel = None
        for v in self.vms:
            row = Gtk.ListBoxRow()
            row.vm_name = v["name"]
            box = Gtk.Box(spacing=10, margin_top=8, margin_bottom=8, margin_start=6, margin_end=6)
            box.append(Gtk.Image(icon_name="computer-symbolic"))
            box.append(Gtk.Label(label=v["name"], xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END))
            row.chip = chip(*state_chip_args(v.get("state")))
            box.append(row.chip)
            row.set_child(box)
            click = Gtk.GestureClick(button=3)
            click.connect("pressed", self._row_menu, row)
            row.add_controller(click)
            self.list.append(row)
            if v["name"] == want:
                sel = row
        if not self.vms:
            self.current = None
            if self.stack.get_visible_child_name() != "host":
                self.stack.set_visible_child_name("empty")
                self.title.set_title(APP_NAME)
            return
        if self.stack.get_visible_child_name() == "host" and not select:
            return
        self.list.select_row(sel or self.list.get_row_at_index(0))

    def _row_menu(self, gesture, _n, x, y, row):
        """Right click on a machine: a small menu with Delete."""
        self.list.select_row(row)
        pop = Gtk.Popover(has_arrow=True)
        pop.set_parent(row)
        rect = Gdk.Rectangle()
        rect.x, rect.y, rect.width, rect.height = int(x), int(y), 1, 1
        pop.set_pointing_to(rect)
        b = Gtk.Button(label=_("Usuń maszynę…"))
        b.add_css_class("flat")
        b.add_css_class("error")
        state = (self._entry(row.vm_name) or {}).get("state")
        b.set_sensitive(state in ("stopped", "broken"))
        if not b.get_sensitive():
            b.set_tooltip_text(_("Najpierw wyłącz maszynę"))

        def go(*_a):
            pop.popdown()
            self._remove()
        b.connect("clicked", go)
        pop.set_child(b)
        pop.connect("closed", lambda p: GLib.idle_add(p.unparent))
        pop.popup()

    def _update_chips(self):
        row = self.list.get_first_child()
        while row is not None:
            v = self._entry(getattr(row, "vm_name", None))
            if v is not None:
                set_chip(row.chip, *state_chip_args(v.get("state")))
            row = row.get_next_sibling()

    def _on_select(self, _lb, row):
        if row is None:
            return
        self.current = row.vm_name
        self.stack.set_visible_child_name("vm")
        self._load_vm()
        self.split.set_show_content(True)

    # ================================================================== the chosen VM
    def _load_vm(self):
        v = self._entry()
        if v is None:
            return
        self.vm_dir = v.get("dir") or ""
        self.cfg = reims.summary(reims.load_config(self.vm_dir), self.vm_dir)
        c = self.cfg
        self._loading = True
        self.title.set_title(v["name"])
        self.name_lab.set_label(v["name"])
        self.r_cpus.set_value(c["cpus"] or 4)
        self.r_ram.set_value(max(2, c["memory_mib"] // 1024))
        self.r_graphics.set_selected(self.graphics.index(c["graphics"]) if c["graphics"] in self.graphics else 0)
        # GPUs by their short names; the one the VM has now is chosen, and choosing it changes nothing
        self.gpu_choices = [n for n, _name, _p in self.gpus]
        names = [reims.short_gpu(name) for _n, name, _p in self.gpus]
        now = next((i for i, (_n, name, _p) in enumerate(self.gpus) if name == c["gpu"]), None)
        if now is None:
            self.gpu_choices.insert(0, None)
            names.insert(0, reims.short_gpu(c["gpu"]) if c["gpu"] else _("automatycznie"))
            now = 0
        self.gpu_initial = now
        self.r_gpu.set_model(Gtk.StringList.new(names))
        self.r_gpu.set_selected(now)
        self.res_list = list(reims.RESOLUTIONS)
        if c["resolution"] and c["resolution"] not in self.res_list:
            self.res_list.insert(0, c["resolution"])
        self.r_res.set_model(Gtk.StringList.new(self.res_list))
        self.r_res.set_selected(self.res_list.index(c["resolution"]) if c["resolution"] in self.res_list else
                                self.res_list.index("1920x1080"))
        rates = list(reims.REFRESH_RATES)
        self.r_rate.set_selected(rates.index(c["refresh_rate"]) if c["refresh_rate"] in rates else 0)
        self.r_border.set_active(c["borderless"])
        self.r_displays.set_value(c["displays"])
        self.r_ssh.set_value(c["ssh_port"])
        self.r_audio.set_active(c["audio"])
        self.r_net.set_active(c["network"])
        self.r_shortcut.set_active(os.path.isfile(reims.shortcut_path(v["name"])))
        self.r_folder.set_subtitle(self.vm_dir)
        self._fill_share()
        self._loading = False
        self.log_view.get_buffer().set_text("")
        self._fill_snapshots()
        self._fill_forwards()
        if self.tabs.get_visible_child_name() == "devices":
            self._fill_devices()
        self._refresh_state()
        self._edited()

    def _form(self):
        """The settings form as a summary, to compare with the loaded one."""
        new = dict(self.cfg)
        new["cpus"] = int(self.r_cpus.get_value())
        new["memory_mib"] = int(self.r_ram.get_value()) * 1024
        if self.cfg["memory_mib"] and new["memory_mib"] // 1024 == self.cfg["memory_mib"] // 1024:
            new["memory_mib"] = self.cfg["memory_mib"]            # 8.5G stays as it is
        new["graphics"] = self.graphics[self.r_graphics.get_selected()]
        new["resolution"] = self.res_list[self.r_res.get_selected()]
        new["refresh_rate"] = reims.REFRESH_RATES[self.r_rate.get_selected()]
        new["borderless"] = self.r_border.get_active()
        new["displays"] = int(self.r_displays.get_value())
        new["ssh_port"] = int(self.r_ssh.get_value())
        new["audio"] = self.r_audio.get_active()
        new["network"] = self.r_net.get_active()
        g = self.r_gpu.get_selected()
        new["gpu_pick"] = (self.gpu_choices[g] if g != self.gpu_initial and g < len(self.gpu_choices)
                           else None)
        return new

    def _edited(self, *_a):
        if self._loading or not self.current:
            return
        vgpu = self.graphics[self.r_graphics.get_selected()] == "reims-vgpu"
        self.g_window.set_visible(vgpu)
        self.r_graphics.set_subtitle(_("Akceleracja GPU i Metal w macOS") if vgpu else
                                     _("Bez akceleracji, w oknie QEMU"))
        changed = bool(reims.set_args(self.current, self.cfg, self._form()))
        stopped = (self._entry() or {}).get("state") == "stopped"
        self.banner.set_revealed(changed and stopped)

    def _apply(self, *_a):
        args = reims.set_args(self.current, self.cfg, self._form())
        if not args:
            return
        rc, out = reims.run(args, timeout=180, ctl=self.ctl)
        if rc != 0:
            alert(self, _("Nie udało się zapisać"), out)
        else:
            self.toast_msg(_("Zapisano. Działa od następnego startu."))
        self._load_vm()

    def _refresh_state(self):
        v = self._entry()
        if v is None:
            return
        st = v.get("state") or "stopped"
        set_chip(self.state_chip, *state_chip_args(st))
        stopped = st == "stopped"
        c = self.cfg
        used = reims.disk_usage(self.vm_dir, c["disk"])
        facts = [f"{c['cpus']} vCPU", f"{c['memory_mib'] / 1024:g} GiB RAM",
                 c["gpu"] or c["graphics"]]
        if c["graphics"] == "reims-vgpu" and c["resolution"]:
            facts.append(f"{c['resolution']} @ {c['refresh_rate']}")
        if c["graphics"] == "reims-vgpu" and c["displays"] > 1:
            facts.append(_("{n} ekrany").format(n=c["displays"]))
        if c["usb"] or c["host_disks"]:
            facts.append(_("USB: {u} · dyski: {d}").format(u=len(c["usb"]), d=len(c["host_disks"])))
        if v.get("headless"):
            facts.append(_("bez okna"))
        self.facts_lab.set_label(" · ".join(facts))
        disk = c["disk"] if os.path.isabs(c["disk"]) else os.path.join(self.vm_dir, c["disk"])
        self.r_disk.set_subtitle(disk + (f"  ·  {used / GIB:.1f} GiB " + _("zajęte") if used else ""))
        if c["installer"]:
            self.r_inst.set_subtitle(c["installer"] + "\n" + _("Po instalacji macOS kliknij „Wysuń instalator”."))
        else:
            self.r_inst.set_subtitle(_("brak — maszyna startuje z dysku"))
        self.b_eject.set_sensitive(bool(c["installer"]))
        self.b_insert.set_sensitive(stopped)
        for r in self.edit_rows:
            r.set_sensitive(stopped)
        self.b_remove.set_sensitive(stopped or st == "broken")
        self.b_delete.set_visible(stopped or st == "broken")
        self.b_snap.set_sensitive(stopped)
        for r in self.snap_rows:
            for b in getattr(r, "buttons", ()):
                b.set_sensitive(stopped)
        self.b_start.set_sensitive(stopped and st != "broken" and not self._starting_here())
        self.a_headless.set_enabled(self.b_start.get_sensitive())
        self.b_view.set_visible(st == "running" and bool(v.get("headless")))
        self.b_fwd_add.set_sensitive(stopped)
        for r in self.fwd_rows:
            for b in getattr(r, "buttons", ()):
                b.set_sensitive(stopped)
        self.r_opencore.set_sensitive(stopped)
        self.b_stop.set_sensitive(st == "running")
        self.b_force.set_sensitive(st in ("running", "paused"))
        self.b_resume.set_visible(st == "paused")
        why = v.get("why") or ""
        if st == "broken":
            why = _("Nie da się odczytać ustawień tej maszyny (vm.toml).")
        self.why_lab.set_label(why)
        self.why_lab.set_visible(bool(why))
        if stopped:
            ok, msg, _d = host.memory_check(c["memory_mib"] or 4096)
            self.mem_lab.set_label(msg)
            self.mem_lab.remove_css_class("warning" if ok else "dim-label")
            self.mem_lab.add_css_class("dim-label" if ok else "warning")
        else:
            self.mem_lab.remove_css_class("warning")
            self.mem_lab.add_css_class("dim-label")
            self.mem_lab.set_label(_("Maszyna działa we własnym oknie. Zamknięcie tej aplikacji jej nie wyłącza."))
        self._edited()

    # ================================================================== actions
    def _start(self, *_a, headless=False):
        share = self.cfg.get("share")
        problem = self._share_problem_text(share) if share else ""
        if problem:                        # QEMU does not start without the folder
            alert(self, _("Nie można udostępnić folderu"), problem)
            return
        if share:                          # an app update may bring a newer setup script
            reims.write_share_script(share["path"], only_refresh=True)
        ok, msg, d = host.memory_check(self.cfg["memory_mib"] or 4096)
        if not ok:
            alert(self, _("Za mało pamięci"),
                  msg + "\n\n" + _("Zamknij inne programy lub maszyny, albo zmniejsz RAM tej maszyny."))
            return
        if d["others"]:
            dlg = Adw.AlertDialog(heading=_("Działa inna maszyna"),
                                  body=_("Działają już: {names}. Dwie maszyny naraz mogą zabrać całą pamięć.").format(
                                      names=", ".join(o["name"] for o in d["others"])))
            dlg.add_response("cancel", _("Anuluj"))
            dlg.add_response("start", _("Uruchom mimo to"))
            dlg.connect("response", lambda _d, r: r == "start" and self._launch(headless))
            dlg.present(self)
            return
        self._launch(headless)

    # ---- start progress
    def _starting_here(self):
        return bool(self.starting and self.starting["name"] == self.current and self.starting["phase"] == "ctl")

    def _show_progress(self):
        """The progress line in the status card for the start being followed, if it is this VM's."""
        st = self.starting
        mine = bool(st and st["name"] == self.current)
        self.prog_box.set_visible(mine)
        if not mine:
            return
        secs = int(time.monotonic() - st["t0"])
        self.prog_time.set_label(f"{secs // 60}:{secs % 60:02d}")
        self.prog_lab.set_label(st["text"])

    def _progress_tick(self):
        st = self.starting
        if not st:
            return False
        if st["phase"] == "boot" and time.monotonic() - st["t_boot"] > 45:
            self.starting = None                  # macOS has had its time; the window is the guest's now
            self.prog_box.set_visible(False)
            return False
        self._show_progress()
        return True

    def _launch(self, headless=False):
        name = self.current
        self.starting = {"name": name, "t0": time.monotonic(), "phase": "ctl", "lines": [],
                         "text": _("Uruchamiam {name}…").format(name=name)}
        self.b_start.set_sensitive(False)
        self.a_headless.set_enabled(False)
        self._show_progress()
        GLib.timeout_add(500, self._progress_tick)
        args = ["start", name] + (["--headless"] if headless else [])

        def on_line(line):
            GLib.idle_add(got, line)

        def got(line):
            st = self.starting
            if st and st["name"] == name and st["phase"] == "ctl":
                st["lines"].append(line)
                stage = reims.start_stage(line)
                st["text"] = (_(stage) + ": " if stage else "") + (line if len(line) < 140 else line[:137] + "…")
                self._show_progress()
            return False

        def work():
            rc = reims.stream(args, on_line, ctl=self.ctl)
            GLib.idle_add(done, rc)

        def done(rc):
            st = self.starting
            out = "\n".join(st["lines"]) if st else ""
            if rc != 0:
                self.starting = None
                self.prog_box.set_visible(False)
                alert(self, _("Nie udało się uruchomić"), out or str(rc))
            elif st:
                st["phase"] = "boot"
                st["t_boot"] = time.monotonic()
                st["text"] = (_("Działa bez okna. macOS się ładuje — „Pokaż w terminalu” pokazuje ekran.") if headless
                              else _("Okno maszyny jest otwarte. macOS się ładuje — to trwa zwykle 1–3 minuty."))
                self._show_progress()
            self._poll()
            return False

        threading.Thread(target=work, daemon=True).start()

    def _view(self, *_a):
        if not open_in_terminal([self.ctl, "view", self.current]):
            alert(self, _("Nie znaleziono terminala"),
                  _("Uruchom w terminalu:") + "\n\n" + reims.pretty(["view", self.current]))

    def _stop(self, *_a):
        name = self.current
        self.b_stop.set_sensitive(False)
        self.toast_msg(_("Zamykam macOS w {name}…").format(name=name))

        def work():
            rc, out = reims.run(["stop", name], timeout=max(120, self.cfg.get("stop_timeout", 90) + 30), ctl=self.ctl)
            GLib.idle_add(done, rc, out)

        def done(rc, out):
            if rc != 0:
                alert(self, _("Nie udało się"), out)
            self._poll()
            return False

        threading.Thread(target=work, daemon=True).start()

    def _force(self, *_a):
        name = self.current
        d = Adw.AlertDialog(heading=_("Wymusić zatrzymanie?"),
                            body=_("Maszyna zostanie zakończona od razu. Niezapisane dane w macOS przepadną."))
        d.add_response("cancel", _("Anuluj"))
        d.add_response("force", _("Wymuś zatrzymanie"))
        d.set_response_appearance("force", Adw.ResponseAppearance.DESTRUCTIVE)

        def resp(_d, r):
            if r == "force":
                rc, out = reims.run(["stop", name, "--force"], timeout=60, ctl=self.ctl)
                if rc != 0:
                    alert(self, _("Nie udało się"), out)
                self._poll()
        d.connect("response", resp)
        d.present(self)

    def _resume(self, *_a):
        rc, out = reims.run(["resume", self.current], timeout=60, ctl=self.ctl)
        if rc != 0:
            alert(self, _("Nie udało się"), out)
        self._poll()

    # ---- installer
    def _insert(self, *_a):
        d = Gtk.FileDialog(title=_("Obraz instalatora macOS"), modal=True)
        f = Gtk.FileFilter()
        f.set_name(_("Obrazy dysków"))
        for p in IMAGE_PATTERNS:
            f.add_pattern(p)
        store = Gio.ListStore.new(Gtk.FileFilter)
        store.append(f)
        d.set_filters(store)
        d.open(self, None, self._insert_picked)

    def _insert_picked(self, d, res):
        try:
            f = d.open_finish(res)
        except GLib.Error:
            return
        if not f or not f.get_path():
            return
        TaskDialog(self, _("Instalator"), ["insert", self.current, f.get_path()],
                   on_done=lambda ok, out: self._load_vm(), stoppable=False)

    def _eject(self, *_a):
        rc, out = reims.run(["eject", self.current], timeout=60, ctl=self.ctl)
        if rc != 0:
            alert(self, _("Nie udało się"), out)
        else:
            self.toast_msg(_("Instalator wysunięty"))
        self._load_vm()

    def _open_folder(self, *_a):
        if self.vm_dir:
            Gtk.FileLauncher.new(Gio.File.new_for_path(self.vm_dir)).launch(self, None, None)

    # ---- snapshots
    def _fill_snapshots(self):
        for r in self.snap_rows:
            self.g_snap.remove(r)
        self.snap_rows = []
        rc, out = reims.run(["snapshot", "list", self.current], timeout=30, ctl=self.ctl)
        snaps = reims.parse_snapshots(out) if rc == 0 else []
        if not snaps:
            row = Adw.ActionRow(title=_("Brak migawek") if rc == 0 else _("Nie udało się odczytać migawek"),
                                subtitle="" if rc == 0 else out[:200])
            self.g_snap.add(row)
            self.snap_rows.append(row)
            return
        for s in snaps:
            row = Adw.ActionRow(title=GLib.markup_escape_text(s["name"]),
                                subtitle=GLib.markup_escape_text(f"{s['taken']} · {s['space']}"))
            b_restore = Gtk.Button(label=_("Przywróć"), valign=Gtk.Align.CENTER)
            b_restore.connect("clicked", lambda _b, n=s["name"]: self._snap_restore(n))
            b_del = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=_("Usuń migawkę"),
                               valign=Gtk.Align.CENTER)
            b_del.add_css_class("flat")
            b_del.connect("clicked", lambda _b, n=s["name"]: self._snap_delete(n))
            row.add_suffix(b_restore)
            row.add_suffix(b_del)
            row.buttons = (b_restore, b_del)
            self.g_snap.add(row)
            self.snap_rows.append(row)

    def _snap_take(self, *_a):
        d = Adw.AlertDialog(heading=_("Zapisz migawkę"),
                            body=_("Nazwa migawki (puste = data i godzina):"))
        entry = Gtk.Entry(placeholder_text=_("np. przed aktualizacją"), activates_default=True)
        d.set_extra_child(entry)
        d.add_response("cancel", _("Anuluj"))
        d.add_response("take", _("Zapisz"))
        d.set_response_appearance("take", Adw.ResponseAppearance.SUGGESTED)
        d.set_default_response("take")

        def resp(_d, r):
            if r != "take":
                return
            args = ["snapshot", "take", self.current]
            if entry.get_text().strip():
                args.append(entry.get_text().strip())
            TaskDialog(self, _("Migawka"), args, on_done=lambda ok, out: self._fill_snapshots())
        d.connect("response", resp)
        d.present(self)

    def _snap_restore(self, snap):
        d = Adw.AlertDialog(heading=_("Przywrócić „{s}”?").format(s=snap),
                            body=_("Dysk i ustawienia wrócą do stanu z migawki. Wszystko, co zmieniło się potem, "
                                   "przepadnie. Migawka zostaje."))
        d.add_response("cancel", _("Anuluj"))
        d.add_response("restore", _("Przywróć"))
        d.set_response_appearance("restore", Adw.ResponseAppearance.DESTRUCTIVE)
        d.connect("response", lambda _d, r: r == "restore" and TaskDialog(
            self, _("Migawka"), ["snapshot", "restore", self.current, snap, "--yes"],
            on_done=lambda ok, out: self._load_vm()))
        d.present(self)

    def _snap_delete(self, snap):
        d = Adw.AlertDialog(heading=_("Usunąć migawkę „{s}”?").format(s=snap),
                            body=_("Zwolni miejsce, które zajmuje. Tego nie da się cofnąć."))
        d.add_response("cancel", _("Anuluj"))
        d.add_response("del", _("Usuń"))
        d.set_response_appearance("del", Adw.ResponseAppearance.DESTRUCTIVE)
        d.connect("response", lambda _d, r: r == "del" and TaskDialog(
            self, _("Migawka"), ["snapshot", "delete", self.current, snap, "--yes"],
            on_done=lambda ok, out: self._fill_snapshots(), stoppable=False))
        d.present(self)

    # ---- shortcut
    def _shortcut_toggled(self, row, _p):
        if self._loading or not self.current:
            return
        if row.get_active():
            try:
                reims.write_shortcut(self.current, self.ctl, APP_ID)
                self.toast_msg(_("Dodano ikonę „macOS {name}” do menu aplikacji").format(name=self.current))
            except OSError as e:
                alert(self, _("Nie udało się"), str(e))
        else:
            reims.remove_shortcut(self.current)
            self.toast_msg(_("Usunięto ikonę z menu aplikacji"))

    # ---- port forwards
    def _fill_forwards(self):
        for r in self.fwd_rows:
            self.g_fwd.remove(r)
        self.fwd_rows = []
        fwds = self.cfg.get("forwards") or []
        if not fwds:
            row = Adw.ActionRow(title=_("Brak przekierowań"))
            self.g_fwd.add(row)
            self.fwd_rows.append(row)
            return
        for spec in fwds:
            f = reims.parse_forward(spec)
            if f:
                title = _("Port hosta {h} → port {g} w macOS").format(h=f["host_port"], g=f["guest_port"])
                sub = f["protocol"].upper() + " · " + (_("widoczny w sieci lokalnej") if f["everywhere"]
                                                       else _("tylko ten komputer"))
            else:
                title, sub = spec, ""
            row = Adw.ActionRow(title=title, subtitle=sub)
            b = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=_("Usuń"), valign=Gtk.Align.CENTER)
            b.add_css_class("flat")
            b.connect("clicked", lambda _b, sp=spec: self._fwd_set([x for x in fwds if x != sp]))
            row.add_suffix(b)
            row.buttons = (b,)
            self.g_fwd.add(row)
            self.fwd_rows.append(row)

    def _fwd_add(self, *_a):
        d = Adw.AlertDialog(heading=_("Nowe przekierowanie"),
                            body=_("Połączenie z portem hosta trafi do portu w macOS."))
        lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        lb.add_css_class("boxed-list")
        r_host = Adw.SpinRow.new_with_range(1, 65535, 1)
        r_host.set_title(_("Port hosta"))
        r_host.set_value(8080)
        r_guest = Adw.SpinRow.new_with_range(1, 65535, 1)
        r_guest.set_title(_("Port w macOS"))
        r_guest.set_value(80)
        r_proto = Adw.ComboRow(title=_("Protokół"), model=Gtk.StringList.new(["TCP", "UDP"]))
        r_all = Adw.SwitchRow(title=_("Widoczny w sieci lokalnej"),
                              subtitle=_("Wyłączone: tylko z tego komputera (127.0.0.1)"))
        for r in (r_host, r_guest, r_proto, r_all):
            lb.append(r)
        d.set_extra_child(lb)
        d.add_response("cancel", _("Anuluj"))
        d.add_response("add", _("Dodaj"))
        d.set_response_appearance("add", Adw.ResponseAppearance.SUGGESTED)

        def resp(_d, r):
            if r != "add":
                return
            spec = reims.make_forward(("tcp", "udp")[r_proto.get_selected()], int(r_host.get_value()),
                                      int(r_guest.get_value()), r_all.get_active())
            self._fwd_set(list(self.cfg.get("forwards") or []) + [spec])
        d.connect("response", resp)
        d.present(self)

    def _fwd_set(self, forwards):
        rc, out = reims.run(reims.forward_args(self.current, forwards), timeout=60, ctl=self.ctl)
        if rc != 0:
            alert(self, _("Nie udało się zapisać"), out)
        else:
            self.toast_msg(_("Zapisano. Działa od następnego startu."))
        self._load_vm()

    # ---- shared folder
    def _fill_share(self):
        """Shows the loaded VM's shared folder. The caller sets _loading, so nothing is saved."""
        share = self.cfg.get("share")
        self.r_share.set_subtitle(GLib.markup_escape_text(share["path"] if share else _("nie wybrano")))
        self.r_share_mode.set_selected(1 if share and share["readonly"] else 0)
        for w in (self.b_share_open, self.b_share_off, self.r_share_mode, self.r_share_cmd):
            w.set_visible(bool(share))

    def _share_pick(self, *_a):
        name = self.current
        d = Gtk.FileDialog(title=_("Wspólny folder"), modal=True)

        def done(dlg, res):
            try:
                f = dlg.select_folder_finish(res)
            except GLib.Error:             # cancelled
                return
            if f and f.get_path() and name == self.current:
                share = self.cfg.get("share")
                self._share_set({"path": f.get_path(), "readonly": bool(share and share["readonly"])})
        d.select_folder(self, None, done)

    def _share_mode(self, *_a):
        share = self.cfg.get("share") if self.current and not self._loading else None
        readonly = self.r_share_mode.get_selected() == 1
        if share and share["readonly"] != readonly:
            self._share_set({"path": share["path"], "readonly": readonly})

    def _share_open(self, *_a):
        share = self.cfg.get("share")
        if share:
            Gtk.FileLauncher.new(Gio.File.new_for_path(share["path"])).launch(self, None, None)

    def _share_problem_text(self, share):
        return {"missing": _("Tego folderu nie ma: {p}"),
                "broad": _("Nie udostępniaj całego katalogu domowego ani folderów z ustawieniami. Wybierz albo "
                           "utwórz osobny folder."),
                "system": _("To folder systemowy. Wybierz folder w katalogu domowym albo na dodatkowym dysku."),
                "access": _("Nie masz potrzebnych praw do folderu: {p}"),
                }.get(reims.share_problem(share["path"], share["readonly"]), "").format(p=share["path"])

    def _share_set(self, share):
        """Saves the shared folder. Read and write asks first: it opens the folder's permissions."""
        problem = self._share_problem_text(share) if share else ""
        if problem:
            alert(self, _("Nie można udostępnić folderu"), problem)
            self._share_reload()
            return
        if not share or share["readonly"]:
            self._share_save(share)
            return
        name = self.current
        d = Adw.AlertDialog(heading=_("Pozwolić macOS na zapis?"),
                            body=_("macOS będzie mógł zmieniać i usuwać pliki w folderze:\n{p}\n\nAplikacja doda "
                                   "wszystkim użytkownikom prawo zapisu do tego folderu i jego zawartości, bo macOS "
                                   "ma inny numer użytkownika niż Linux.").format(p=share["path"]))
        d.add_response("cancel", _("Anuluj"))
        d.add_response("share", _("Udostępnij"))
        d.set_response_appearance("share", Adw.ResponseAppearance.SUGGESTED)

        def resp(_d, r):
            if r == "share" and name == self.current:
                self._share_save(share)
            else:
                self._share_reload()
        d.connect("response", resp)
        d.present(self)

    def _share_save(self, share):
        failed = reims.share_prepare(share["path"], share["readonly"]) if share else ""
        if failed:
            alert(self, _("Folder nie jest w pełni przygotowany"), failed)
        # vm.toml is read again: `--extra-args` replaces all of them, also ones added since
        extra = reims.summary(reims.load_config(self.vm_dir), self.vm_dir)["extra_args"]
        rc, out = reims.run(reims.share_args(self.current, extra, share), timeout=60, ctl=self.ctl)
        if rc != 0:
            alert(self, _("Nie udało się zapisać"), out)
        else:
            self.toast_msg(_("Zapisano. Działa od następnego startu."))
        self._share_reload()

    def _share_reload(self):
        self.cfg = reims.summary(reims.load_config(self.vm_dir), self.vm_dir)
        self._loading = True
        self._fill_share()
        self._loading = False

    # ---- USB devices and whole disks
    def _fill_devices(self):
        for g, r in self.dev_rows:
            g.remove(r)
        self.dev_rows = []
        name = self.current
        for g in (self.g_usb, self.g_hdisk):
            row = Adw.ActionRow(title=_("Sprawdzam…"))
            g.add(row)
            self.dev_rows.append((g, row))

        def work():
            rc_u, out_u = reims.run(["usb"], timeout=20, ctl=self.ctl)
            rc_d, out_d = reims.run(["disks"], timeout=20, ctl=self.ctl)
            GLib.idle_add(done, rc_u, out_u, rc_d, out_d)

        def done(rc_u, out_u, rc_d, out_d):
            if name != self.current:
                return False
            for g, r in self.dev_rows:
                g.remove(r)
            self.dev_rows = []
            self._fill_usb(reims.parse_usb(out_u) if rc_u == 0 else None, out_u)
            self._fill_hdisks(reims.parse_disks(out_d) if rc_d == 0 else None, out_d)
            return False

        threading.Thread(target=work, daemon=True).start()

    def _dev_row(self, group, title, subtitle, active, sensitive, on_toggle):
        row = Adw.SwitchRow(title=GLib.markup_escape_text(title), subtitle=GLib.markup_escape_text(subtitle),
                            subtitle_lines=3)
        row.set_active(active)
        row.set_sensitive(sensitive)
        row.connect("notify::active", lambda r, _p: on_toggle(r))
        group.add(row)
        self.dev_rows.append((group, row))
        return row

    def _fill_usb(self, devices, out):
        if devices is None:
            row = Adw.ActionRow(title=_("Nie udało się odczytać urządzeń USB"), subtitle=out[:300], subtitle_lines=4)
            self.g_usb.add(row)
            self.dev_rows.append((self.g_usb, row))
            return
        chosen = {u["id"].lower(): u for u in self.cfg.get("usb") or []}
        for dev in devices:
            sub = dev["id"] + (" · " + dev["notes"] if dev["notes"] else "")
            if reims.usb_is_input(dev):
                sub += " · " + _("klawiatura/mysz — host jej nie użyje, gdy maszyna działa")
            self._dev_row(self.g_usb, dev["name"], sub, dev["id"] in chosen, True,
                          lambda r, d=dev: self._usb_toggle(r, d))
        for uid, u in chosen.items():
            if not any(d["id"] == uid for d in devices):
                self._dev_row(self.g_usb, u.get("name") or uid, uid + " · " + _("nie jest podłączone"), True, True,
                              lambda r, d={"id": uid, "name": u.get("name") or uid, "notes": ""}: self._usb_toggle(r, d))
        if not devices and not chosen:
            row = Adw.ActionRow(title=_("Brak urządzeń USB do dania maszynie"))
            self.g_usb.add(row)
            self.dev_rows.append((self.g_usb, row))

    def _usb_toggle(self, row, dev):
        add = row.get_active()
        if add and reims.usb_is_input(dev):
            d = Adw.AlertDialog(heading=_("Dać maszynie „{n}”?").format(n=dev["name"]),
                                body=_("To klawiatura lub mysz. Gdy maszyna działa, będzie działać tylko w macOS, "
                                       "nie w Linuksie. Wróci do hosta po zatrzymaniu maszyny."))
            d.add_response("cancel", _("Anuluj"))
            d.add_response("give", _("Daj maszynie"))
            d.set_response_appearance("give", Adw.ResponseAppearance.DESTRUCTIVE)

            def resp(_d, r):
                if r == "give":
                    self._dev_cmd(["usb", self.current, "--add", dev["id"]])
                else:
                    self._fill_devices()
            d.connect("response", resp)
            d.present(self)
            return
        self._dev_cmd(["usb", self.current, "--add" if add else "--remove", dev["id"]])

    def _fill_hdisks(self, disks, out):
        if disks is None:
            row = Adw.ActionRow(title=_("Nie udało się odczytać dysków"), subtitle=out[:300], subtitle_lines=4)
            self.g_hdisk.add(row)
            self.dev_rows.append((self.g_hdisk, row))
            return
        chosen = {d["path"]: d for d in self.cfg.get("host_disks") or []}
        for dk in disks:
            on = dk["path"] in chosen
            sub = dk["path"] + (" · " + dk["notes"] if dk["notes"] else "")
            self._dev_row(self.g_hdisk, dk["name"], sub, on, dk["usable"] or on,
                          lambda r, d=dk: self._dev_cmd(["disks", self.current,
                                                         "--add" if r.get_active() else "--remove", d["path"]]))
        for path, dk in chosen.items():
            if not any(d["path"] == path for d in disks):
                self._dev_row(self.g_hdisk, dk.get("name") or path, path + " · " + _("nie jest podłączony"), True,
                              True, lambda r, p=path: self._dev_cmd(["disks", self.current, "--remove", p]))
        if not disks and not chosen:
            row = Adw.ActionRow(title=_("Brak dysków"))
            self.g_hdisk.add(row)
            self.dev_rows.append((self.g_hdisk, row))

    def _dev_cmd(self, args):
        rc, out = reims.run(args, timeout=60, ctl=self.ctl)
        if rc != 0:
            alert(self, _("Nie udało się"), out)
        elif out:
            self.toast_msg(out.splitlines()[-1][:140])
        self.cfg = reims.summary(reims.load_config(self.vm_dir), self.vm_dir)
        self._fill_devices()
        self._refresh_state()

    # ---- report, OpenCore, reims-ctl update
    def _report(self, *_a):
        TaskDialog(self, _("Raport błędu"), ["report", self.current],
                   on_done=lambda ok, out: ok and self._open_downloads(), stoppable=False)

    def _open_downloads(self):
        path = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~")
        Gtk.FileLauncher.new(Gio.File.new_for_path(path)).launch(self, None, None)

    def _update_opencore(self, *_a):
        d = Adw.AlertDialog(heading=_("Odświeżyć OpenCore?"),
                            body=_("reims-ctl zastąpi obraz OpenCore maszyny nowym, z tym samym numerem seryjnym "
                                   "„Maca”. Zrób to po aktualizacji reims-ctl albo gdy raport tak radzi."))
        d.add_response("cancel", _("Anuluj"))
        d.add_response("go", _("Odśwież"))
        d.set_response_appearance("go", Adw.ResponseAppearance.SUGGESTED)
        d.connect("response", lambda _d, r: r == "go" and TaskDialog(
            self, "OpenCore", ["update-opencore", self.current], on_done=lambda ok, out: self._load_vm(),
            stoppable=False))
        d.present(self)

    def _update_reims(self, *_a):
        d = Adw.AlertDialog(heading=_("Aktualizować reims-ctl?"),
                            body=_("„reims-ctl update” pobierze nową wersję z repozytorium, z którego go "
                                   "zainstalowano, i zbuduje go razem z QEMU (to może potrwać). Otworzy się "
                                   "terminal; jeśli poprosi o hasło, wpisujesz je sam. Działające maszyny zostają "
                                   "na starej wersji do następnego startu."))
        d.add_response("cancel", _("Anuluj"))
        d.add_response("go", _("Aktualizuj w terminalu"))
        d.set_response_appearance("go", Adw.ResponseAppearance.SUGGESTED)

        def resp(_d, r):
            if r == "go" and not open_in_terminal([self.ctl, "update"]):
                alert(self, _("Nie znaleziono terminala"), _("Uruchom w terminalu:") + "\n\n" + reims.pretty(["update"]))
        d.connect("response", resp)
        d.present(self)

    # ---- log
    def _load_log(self, serial=False):
        args = ["logs", "-n", "80", self.current] + (["--serial"] if serial else [])
        rc, out = reims.run(args, timeout=20, ctl=self.ctl)
        self.log_view.get_buffer().set_text(out or _("(pusto)"))

    # ---- delete
    def _remove(self, *_a):
        name = self.current
        d = Adw.AlertDialog(heading=_("Usunąć „{name}”?").format(name=name),
                            body=_("„Usuń wszystko” kasuje trwale katalog maszyny: dysk z zainstalowanym macOS, "
                                   "migawki, OpenCore i ustawienia ({dir}). Tego nie da się cofnąć.\n\n"
                                   "„Tylko z listy” zostawia pliki na dysku.").format(dir=self.vm_dir))
        d.add_response("cancel", _("Anuluj"))
        d.add_response("keep", _("Tylko z listy"))
        d.add_response("all", _("Usuń wszystko"))
        d.set_response_appearance("all", Adw.ResponseAppearance.DESTRUCTIVE)

        def resp(_d, r):
            if r not in ("keep", "all"):
                return
            args = ["delete", name, "--yes"] + (["--keep-files"] if r == "keep" else [])
            rc, out = reims.run(args, timeout=300, ctl=self.ctl)
            if rc != 0:
                alert(self, _("Nie udało się usunąć"), out)
            else:
                reims.remove_shortcut(name)
                self.current = None
                self.toast_msg(_("Usunięto {name}").format(name=name))
            self._poll(first=True)
        d.connect("response", resp)
        d.present(self)

    # ================================================================== misc
    def _copy(self, text):
        Gdk.Display.get_default().get_clipboard().set(text)
        self.toast_msg(_("Skopiowano"))

    def new_vm(self):
        if not self.ctl:
            return
        from .wizard import Wizard
        Wizard(self, [v["name"] for v in self.vms], self.gpus, self._created).present(self)

    def _created(self, name):
        self._poll(select=name)
        self.toast_msg(_("Utworzono maszynę {name}").format(name=name))


_MENU = """<interface><menu id="menu"><section>
<item><attribute name="label">{prefs}</attribute><attribute name="action">app.preferences</attribute></item>
<item><attribute name="label">{about}</attribute><attribute name="action">app.about</attribute></item>
<item><attribute name="label">{quit}</attribute><attribute name="action">app.quit</attribute></item>
</section></menu></interface>"""
