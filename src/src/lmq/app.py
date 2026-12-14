"""Application: theme, actions, main window."""
import os
import shutil
import subprocess
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from . import APP_ID, APP_NAME, PKG_NAME, VERSION, WEBSITE, desktop, settings  # noqa: E402
from .i18n import _  # noqa: E402


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        GLib.set_application_name(APP_NAME)
        self.win = None

    def do_startup(self):
        Adw.Application.do_startup(self)
        from .ui.themes import Themes
        self.themes = Themes()
        self.themes.apply(settings.load()["theme"])
        for name, cb, accel in (("quit", self._quit, "<Control>q"),
                                ("preferences", self._prefs, "<Control>comma"),
                                ("new-vm", lambda *_: self.win and self.win.new_vm(), "<Control>n"),
                                ("about", self._about, None)):
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", cb)
            self.add_action(a)
            if accel:
                self.set_accels_for_action("app." + name, [accel])
        Gtk.Window.set_default_icon_name(APP_ID)
        icons = os.path.dirname(desktop.icon_file(False) or "")
        if icons:
            Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).add_search_path(icons)
        Adw.StyleManager.get_default().connect("notify::dark", lambda *_: self._icon())
        self._icon()
        self._start_icon_watch()

    def _quit(self, *_a):
        """Quit ends the app and its session helper (tray, icon sync) too; running VMs keep running.
        The helper comes back at the next login or the next start of the app."""
        desktop.quit_helper()
        self.quit()

    def _icon(self):
        try:
            desktop.apply_icon()
        except Exception as e:  # noqa: BLE001
            print("icon:", e)

    @staticmethod
    def _start_icon_watch():
        """The autostart helper runs from the next login; start it now too (it keeps one instance itself)."""
        exe = shutil.which(PKG_NAME)
        if exe and os.environ.get("LMQ_NO_ICON_WATCH") != "1":
            subprocess.Popen([exe, "--icon-sync-watch"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)

    def do_activate(self):
        if self.win is None:
            from .ui.window import Window
            self.win = Window(self)
        self.win.present()

    def _prefs(self, *_a):
        from .ui.prefs import Prefs
        Prefs(self.themes).present(self.win)

    def _about(self, *_a):
        d = Adw.AboutDialog(application_name=APP_NAME, application_icon=APP_ID, version=VERSION,
                            developer_name="JGu", website=WEBSITE, issue_url=WEBSITE + "/issues",
                            comments=_("Graficzna nakładka na Reims vGPU (reims-ctl): tworzy, uruchamia i zarządza maszynami "
                                       "wirtualnymi macOS z akceleracją GPU. Wszystkie zmiany wykonuje reims-ctl.") +
                            "\n\n" + _("Licencja Apple dopuszcza maszyny wirtualne macOS tylko na sprzęcie Apple.") +
                            "\n\nCreated by: JGu · Supported by Claude")
        d.present(self.win)


def main():
    return App().run(sys.argv)
