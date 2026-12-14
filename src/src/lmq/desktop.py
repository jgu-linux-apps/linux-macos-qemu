"""Desktop integration: the app icon follows the light/dark system theme, also while the app is closed
(a session autostart entry runs watch())."""
import os

from gi.repository import Gio, GLib

from . import APP_ID

USER_ICON = os.path.join(GLib.get_user_data_dir(), "icons/hicolor/scalable/apps", APP_ID + ".svg")
SYSTEM_DESKTOP = os.path.join("/usr/share/applications", APP_ID + ".desktop")
ICONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "icons")


def icon_file(dark):
    for base in (ICONS, "/usr/share/linux-macos-qemu/data/icons"):
        p = os.path.realpath(os.path.join(base, "app-dark.svg" if dark else "app-light.svg"))
        if os.path.exists(p):
            return p
    return None


def system_dark():
    try:
        src = Gio.SettingsSchemaSource.get_default()
        if src and src.lookup("org.gnome.desktop.interface", True):
            s = Gio.Settings.new("org.gnome.desktop.interface")
            if s.get_string("color-scheme") == "prefer-dark":
                return True
            return "-dark" in s.get_string("gtk-theme").lower()
    except Exception:  # noqa: BLE001
        pass
    return False


def _write_if_changed(path, data):
    try:
        with open(path, "rb") as f:
            if f.read() == data:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "wb") as f:
        f.write(data)
    os.replace(path + ".tmp", path)
    return True


def apply_icon(dark=None):
    """As in the other apps of the series: in dark mode the dark icon is copied under the app's icon name into
    ~/.local/share/icons/hicolor (it wins over /usr/share), in light mode the copy is removed, and the icon theme
    folders are touched so GNOME Shell re-reads them."""
    if not os.path.exists(SYSTEM_DESKTOP):          # uninstalled: clean up
        if os.path.exists(USER_ICON):
            os.remove(USER_ICON)
        return None
    dark = system_dark() if dark is None else dark
    changed = False
    if dark:
        src = icon_file(True)
        if src:
            with open(src, "rb") as f:
                changed = _write_if_changed(USER_ICON, f.read())
    elif os.path.exists(USER_ICON):
        os.remove(USER_ICON)
        changed = True
    if changed:
        base = os.path.join(GLib.get_user_data_dir(), "icons", "hicolor")
        for d in (base, os.path.dirname(base)):
            try:
                os.utime(d, None)                    # GNOME Shell watches the theme folders' mtime
            except OSError:
                pass
    return "dark" if dark else "light"


_BUS = None          # keep the connection: GIO holds the shared bus only weakly, and the owned name
                     # is released as soon as the connection is finalised

HELPER_NAME = APP_ID + ".Helper"                # the session helper's bus name (since 0.3.0)
OLD_HELPER_NAMES = (APP_ID + ".IconSync",)      # 0.2.x helpers: icon sync only, replaced by the new one
HELPER_PATH = "/io/github/jgu/LinuxMacosQemu/Helper"
HELPER_IFACE = APP_ID + ".Helper"
CODE_DIR = os.path.dirname(os.path.abspath(__file__))


def _call(bus, method, args, reply):
    return bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", method,
                         GLib.Variant(*args) if args else None, GLib.VariantType(reply), Gio.DBusCallFlags.NONE,
                         3000, None).unpack()[0]


def _owner_pid(bus, name):
    try:
        return _call(bus, "GetConnectionUnixProcessID", ("(s)", (name,)), "(u)")
    except GLib.Error:
        return 0                                 # nobody owns it


def is_helper_process(pid, proc="/proc"):
    """Is pid a linux-macos-qemu session helper (never end any other process)?"""
    try:
        with open(os.path.join(proc, str(pid), "cmdline"), "rb") as f:
            argv = f.read().split(b"\0")
    except OSError:
        return False
    return b"--icon-sync-watch" in argv and any(b"linux-macos-qemu" in a for a in argv)


def process_start(pid, proc="/proc"):
    """When pid started, in seconds since the epoch (0 when unknown)."""
    try:
        with open(os.path.join(proc, str(pid), "stat"), encoding="utf-8") as f:
            ticks = int(f.read().rsplit(")", 1)[1].split()[19])
        with open(os.path.join(proc, "stat"), encoding="utf-8") as f:
            btime = next(int(line.split()[1]) for line in f if line.startswith("btime"))
        return btime + ticks / os.sysconf("SC_CLK_TCK")
    except (OSError, ValueError, IndexError, StopIteration):
        return 0


def code_mtime(code_dir=CODE_DIR):
    """When this code was installed: the newest of its modules' modification times."""
    newest = 0
    for dirpath, _d, files in os.walk(code_dir):
        for fn in files:
            if fn.endswith(".py"):
                try:
                    newest = max(newest, os.stat(os.path.join(dirpath, fn)).st_mtime)
                except OSError:
                    pass
    return newest


def outdated(pid, proc="/proc", code_dir=CODE_DIR):
    """A helper that started before this code was installed runs the older version still in its memory."""
    started = process_start(pid, proc)
    return bool(started) and started < code_mtime(code_dir)


def _end(pid):
    import signal
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        pass


def single_instance():
    """Claims the helper's bus name. A 0.2.x helper (".IconSync") is ended, and so is a helper that runs code
    older than the installed one (after an upgrade); a current one keeps running and this one gives way."""
    global _BUS
    import time
    try:
        bus = _BUS = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        for old in OLD_HELPER_NAMES:
            pid = _owner_pid(bus, old)
            if pid and is_helper_process(pid):
                _end(pid)
        for _attempt in range(16):
            if _call(bus, "RequestName", ("(su)", (HELPER_NAME, 4)), "(u)") in (1, 4):
                return True
            pid = _owner_pid(bus, HELPER_NAME)
            if not (pid and is_helper_process(pid) and outdated(pid)):
                return False                     # a current helper runs: one is enough
            _end(pid)
            time.sleep(0.25)                     # until it has let the name go
        return False
    except GLib.Error:
        return True


def quit_helper():
    """Asks the running helper (tray, icon sync) to end: the app's Quit ends everything but running VMs."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        bus.call_sync(HELPER_NAME, HELPER_PATH, HELPER_IFACE, "Quit", None, None,
                      Gio.DBusCallFlags.NO_AUTO_START, 1500, None)
        return True
    except GLib.Error:
        return False


def watch():
    """The session helper: icon sync, tray and notifications (background.run)."""
    from . import background
    background.run()
