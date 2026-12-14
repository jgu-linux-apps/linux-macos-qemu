"""Small UI helpers shared by the window and dialogs."""
import os

from gi.repository import Adw, Gio, Gtk

from ..i18n import _


def chip(text, kind=""):
    lab = Gtk.Label(label=text, valign=Gtk.Align.CENTER)
    lab.add_css_class("lmq-chip")
    if kind:
        lab.add_css_class(kind)
    return lab


def set_chip(lab, text, kind):
    lab.set_label(text)
    for k in ("ok", "warn", "off"):
        lab.remove_css_class(k)
    if kind:
        lab.add_css_class(kind)


STATE_TEXT = {"running": ("Działa", "ok"), "paused": ("Wstrzymana", "warn"), "stopped": ("Zatrzymana", "off"),
              "broken": ("Uszkodzona", "warn")}
_MARK = (_("Działa"), _("Wstrzymana"), _("Zatrzymana"), _("Uszkodzona"))   # keeps the strings visible to the translation check


def state_chip_args(state):
    text, kind = STATE_TEXT.get(state, STATE_TEXT["stopped"])
    return _(text), kind


class FileRow(Adw.ActionRow):
    """A row that shows a chosen file and opens a file dialog."""

    def __init__(self, title, subtitle_empty, on_change, patterns=None):
        super().__init__(title=title)
        self.path = ""
        self.empty = subtitle_empty
        self.on_change = on_change
        self.patterns = patterns
        self.set_subtitle(subtitle_empty)
        self.set_subtitle_lines(2)
        self.btn = Gtk.Button(label=_("Wybierz…"), valign=Gtk.Align.CENTER)
        self.btn.connect("clicked", self._pick)
        self.add_suffix(self.btn)

    def set_path(self, path):
        self.path = path or ""
        self.set_subtitle(self.path or self.empty)
        if self.path and not os.path.isfile(self.path):
            self.set_subtitle(self.path + "  — " + _("nie ma takiego pliku"))

    def set_sensitive_button(self, on):
        self.btn.set_sensitive(on)

    def _pick(self, *_a):
        d = Gtk.FileDialog(title=self.get_title(), modal=True)
        if self.patterns:
            f = Gtk.FileFilter()
            f.set_name(_("Obrazy dysków"))
            for p in self.patterns:
                f.add_pattern(p)
            store = Gio.ListStore.new(Gtk.FileFilter)
            store.append(f)
            allf = Gtk.FileFilter()
            allf.set_name(_("Wszystkie pliki"))
            allf.add_pattern("*")
            store.append(allf)
            d.set_filters(store)
        if self.path:
            d.set_initial_file(Gio.File.new_for_path(self.path))
        d.open(self.get_root(), None, self._done)

    def _done(self, d, res):
        try:
            f = d.open_finish(res)
        except Exception:  # noqa: BLE001  (cancelled)
            return
        if f and f.get_path():
            self.set_path(f.get_path())
            self.on_change(self.path)


IMAGE_PATTERNS = ["*.iso", "*.dmg", "*.img", "*.qcow2", "*.raw"]


def alert(parent, heading, body, ok=None):
    d = Adw.AlertDialog(heading=heading, body=body)
    d.add_response("close", ok or _("Zamknij"))
    d.present(parent)
    return d


def wide_page(*children, max_width=980):
    """A scrolling page whose content may grow to max_width (an Adw.PreferencesPage stops at
    about 600 px, which squeezes long rows and buttons)."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24, margin_top=18, margin_bottom=24,
                  margin_start=18, margin_end=18)
    for c in children:
        box.append(c)
    clamp = Adw.Clamp(maximum_size=max_width, tightening_threshold=max_width - 200, child=box)
    sc = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
    sc.set_child(clamp)
    sc.box = box
    return sc


def button_box(*buttons):
    """Buttons that wrap to a new line instead of shrinking to "U…" when the window is narrow."""
    wb = Adw.WrapBox(child_spacing=8, line_spacing=8)
    for b in buttons:
        wb.append(b)
    return wb

