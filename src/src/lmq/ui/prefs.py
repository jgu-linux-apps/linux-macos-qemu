"""Settings: appearance and language."""
from gi.repository import Adw, Gtk

from .. import settings
from ..i18n import _
from .themes import THEMES

LANGS = ("auto", "pl", "en")


class Prefs(Adw.PreferencesDialog):
    def __init__(self, themes):
        super().__init__(title=_("Ustawienia"))
        self.themes = themes
        s = settings.load()
        page = Adw.PreferencesPage(title=_("Ogólne"), icon_name="preferences-system-symbolic")

        g = Adw.PreferencesGroup(title=_("Wygląd"))
        theme = Adw.ComboRow(title=_("Motyw"), subtitle=_("Jasny i ciemny według systemu"),
                             model=Gtk.StringList.new([_("System"), _("Aurora")]))
        theme.set_selected(THEMES.index(s["theme"]) if s["theme"] in THEMES else 1)
        theme.connect("notify::selected", self._theme)
        lang = Adw.ComboRow(title=_("Język"), subtitle=_("Zmiana działa po ponownym uruchomieniu"),
                            model=Gtk.StringList.new([_("Systemowy"), "Polski", "English"]))
        lang.set_selected(LANGS.index(s["language"]) if s["language"] in LANGS else 0)
        lang.connect("notify::selected", lambda r, _p: settings.save({"language": LANGS[r.get_selected()]}))
        g.add(theme)
        g.add(lang)
        page.add(g)

        g = Adw.PreferencesGroup(title=_("Zasobnik"))
        tray = Adw.SwitchRow(title=_("Ikona w zasobniku"),
                             subtitle=_("Lista maszyn, start i wyłączanie z górnego paska, także gdy ta aplikacja jest "
                                        "zamknięta. Powiadomienie, gdy maszyna się zatrzyma."))
        tray.set_active(bool(s.get("tray", True)))
        tray.connect("notify::active", lambda r, _p: settings.save({"tray": r.get_active()}))
        g.add(tray)
        page.add(g)

        self.add(page)

    def _theme(self, row, _p):
        name = THEMES[row.get_selected()]
        settings.save({"theme": name})
        self.themes.apply(name)
