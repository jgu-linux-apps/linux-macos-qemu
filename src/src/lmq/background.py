"""The session helper (autostart, `linux-macos-qemu --icon-sync-watch`), one per session (a bus name):
- the launcher icon follows the light/dark system theme, also while the app is closed (desktop.apply_icon);
- the tray icon (optional, Settings → Tray icon) lists the VMs, starts and shuts them down, and opens the app;
- a notification when a VM stops (also one the app did not start)."""
import os
import shutil
import subprocess

from gi.repository import Gio, GLib

from . import APP_ID, APP_NAME, PKG_NAME, desktop, host, reims, settings
from .i18n import _

POLL_RUNNING_S = 4
POLL_IDLE_S = 12
TRAY_ICON = "lmq-tray"              # a new name when the artwork changes: the AppIndicator extension caches by name
TRAY_ICON_RUNNING = "lmq-tray-run"


def tray_items(vms, open_app, start, stop, hide, quit_all=None):
    """The tray menu for `vms` (list --json entries): [(id, label, callback or None)]; a separator has label None.
    Ids are > 0 and stable per position."""
    items = [(1, _("Otwórz {app}").format(app=APP_NAME), open_app), (2, None, None)]
    for i, v in enumerate(vms[:20]):
        base = 10 + i * 2
        st = v.get("state") or "stopped"
        mark = {"running": "●", "paused": "◐"}.get(st, "○")
        word = {"running": _("działa"), "paused": _("wstrzymana"), "broken": _("uszkodzona")}.get(st, _("zatrzymana"))
        items.append((base, f"{mark} {v['name']} — {word}", None))
        if st == "running":
            items.append((base + 1, "      " + _("Wyłącz"), lambda n=v["name"]: stop(n)))
        elif st == "stopped":
            items.append((base + 1, "      " + _("Uruchom"), lambda n=v["name"]: start(n)))
    if not vms:
        items.append((9, _("Brak maszyn"), None))
    items += [(98, None, None), (99, _("Ukryj ikonę w zasobniku"), hide),
              (100, _("Zakończ (maszyny działają dalej)"), quit_all)]
    return items


def stopped_now(before, after):
    """Names that ran in `before` and no longer run in `after` ({name: state} maps)."""
    return sorted(n for n, st in before.items() if st in ("running", "paused") and after.get(n) not in ("running", "paused"))


class Background:
    def __init__(self):
        self.ctl = reims.binary()
        self.tray = None
        self.states = None            # {name: state} from the last poll
        self.vms = []
        self.settings_mtime = None
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self._settings_changed()
        self._poll()

    # ------------------------------------------------ settings
    def _settings_changed(self):
        try:
            m = os.stat(settings.FILE).st_mtime
        except OSError:
            m = 0
        if m == self.settings_mtime:
            return
        self.settings_mtime = m
        want = settings.load().get("tray", True)
        if want and self.tray is None:
            from .tray import Tray
            self.tray = Tray(APP_ID, APP_NAME, TRAY_ICON, self.open_app, self._items())
        elif not want and self.tray is not None:
            self.tray.close()
            self.tray = None

    def _items(self):
        return tray_items(self.vms, self.open_app, self.start, self.stop, self.hide, self.quit_all)

    # ------------------------------------------------ polling
    def _poll(self):
        self._settings_changed()
        self.ctl = self.ctl or reims.binary()
        vms = reims.list_vms(reims.run(["list", "--json"], timeout=15, ctl=self.ctl)[1]) if self.ctl else []
        now = {v["name"]: v.get("state") or "stopped" for v in vms}
        if self.states is not None:
            for name in stopped_now(self.states, now):
                self.notify(_("{name} zatrzymana").format(name=name), _("Maszyna macOS nie działa."))
        changed = now != self.states
        self.states, self.vms = now, vms
        if self.tray is not None and changed:
            self.tray.set_items(self._items())
            running = [n for n, st in now.items() if st == "running"]
            self.tray.set_icon(TRAY_ICON_RUNNING if running else TRAY_ICON)
            self.tray.set_tooltip(_("Działa: {names}").format(names=", ".join(running)) if running
                                  else _("Żadna maszyna nie działa"))
        running = any(st in ("running", "paused") for st in now.values())
        GLib.timeout_add_seconds(POLL_RUNNING_S if running else POLL_IDLE_S, lambda: (self._poll(), False)[1])

    def _poll_soon(self):
        GLib.timeout_add_seconds(2, lambda: (self._poll_once(), False)[1])

    def _poll_once(self):
        vms = reims.list_vms(reims.run(["list", "--json"], timeout=15, ctl=self.ctl)[1]) if self.ctl else []
        now = {v["name"]: v.get("state") or "stopped" for v in vms}
        if now != self.states and self.tray is not None:
            self.vms = vms
            self.tray.set_items(self._items())

    # ------------------------------------------------ actions
    def open_app(self):
        exe = shutil.which(PKG_NAME)
        if exe:
            subprocess.Popen([exe], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True, env=reims.env())

    def start(self, name):
        cfg = reims.summary(reims.load_config(next((v.get("dir") or "" for v in self.vms if v["name"] == name), "")))
        ok, msg, _d = host.memory_check(cfg["memory_mib"] or 4096)
        if not ok:
            self.notify(_("Nie uruchomiono {name}").format(name=name), msg)
            return
        self._run_bg(["start", name], _("Nie udało się uruchomić {name}").format(name=name))

    def stop(self, name):
        self._run_bg(["stop", name], _("Nie udało się wyłączyć {name}").format(name=name))

    def quit_all(self):
        """Tray → Quit: closes the app's window too, and ends this helper. Running VMs keep running."""
        try:
            Gio.DBusActionGroup.get(self.bus, APP_ID, "/" + APP_ID.replace(".", "/")).activate_action("quit", None)
        except GLib.Error:
            pass
        GLib.timeout_add(300, lambda: (quit_loop(), False)[1])

    def close(self):
        if self.tray is not None:
            self.tray.close()
            self.tray = None

    def hide(self):
        settings.save({"tray": False})
        self._settings_changed()
        self.notify(_("Ikona w zasobniku ukryta"), _("Włączysz ją znów w Ustawieniach aplikacji."))

    def _run_bg(self, args, fail_title):
        """Runs reims-ctl as a child GLib watches (the output goes to a temp file, so a QEMU that kept the
        descriptor could never block us); a failure becomes a notification."""
        if not self.ctl:
            return
        import tempfile
        log = tempfile.TemporaryFile()
        try:
            p = subprocess.Popen([self.ctl, *args], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                 env=reims.env(), start_new_session=True)
        except OSError as e:
            log.close()
            self.notify(fail_title, str(e))
            return

        def ended(_pid, status):
            try:
                code = os.waitstatus_to_exitcode(status)
            except ValueError:
                code = status
            if code != 0:
                log.seek(0)
                out = log.read().decode(errors="replace").strip()
                self.notify(fail_title, out[-300:] or str(code))
            log.close()
            self._poll_soon()
        GLib.child_watch_add(GLib.PRIORITY_DEFAULT, p.pid, ended)
        self._poll_soon()

    def notify(self, title, body):
        try:
            self.bus.call("org.freedesktop.Notifications", "/org/freedesktop/Notifications",
                          "org.freedesktop.Notifications", "Notify",
                          GLib.Variant("(susssasa{sv}i)", (APP_NAME, 0, APP_ID, title, body, [],
                                                          {"desktop-entry": GLib.Variant("s", APP_ID)}, -1)),
                          None, Gio.DBusCallFlags.NONE, 3000, None, None, None)
        except GLib.Error:
            pass


HELPER_XML = """<node><interface name="%s"><method name="Quit"/></interface></node>""" % desktop.HELPER_IFACE
_LOOP = None


def quit_loop():
    bg = getattr(run, "bg", None)
    if bg is not None:
        bg.close()
    if _LOOP is not None:
        _LOOP.quit()


def _export_quit(bus):
    """The helper's own D-Bus object: Quit, which the app's Quit calls."""
    info = Gio.DBusNodeInfo.new_for_xml(HELPER_XML).interfaces[0]

    def call(_conn, _sender, _path, _iface, method, _params, invocation):
        invocation.return_value(None)
        if method == "Quit":
            GLib.idle_add(lambda: (quit_loop(), False)[1])
    try:
        bus.register_object(desktop.HELPER_PATH, info, call, None, None)
    except GLib.Error:
        pass


def run():
    """Entry point of `--icon-sync-watch` (the autostart entry and the app's own start)."""
    global _LOOP
    if not desktop.single_instance():
        return
    import signal
    _LOOP = GLib.MainLoop()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: (quit_loop(), False)[1])
    if desktop._BUS is not None:
        _export_quit(desktop._BUS)
    desktop.apply_icon()
    src = Gio.SettingsSchemaSource.get_default()
    if src and src.lookup("org.gnome.desktop.interface", True):
        s = Gio.Settings.new("org.gnome.desktop.interface")
        s.connect("changed::color-scheme", lambda *_: desktop.apply_icon())
        s.connect("changed::gtk-theme", lambda *_: desktop.apply_icon())
        run.settings = s                     # keep it alive
    if os.path.exists(desktop.SYSTEM_DESKTOP) or os.environ.get("LMQ_DEV") == "1":
        run.bg = Background()
    _LOOP.run()
