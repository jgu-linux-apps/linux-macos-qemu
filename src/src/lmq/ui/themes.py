"""Themes: System (Adwaita) and Aurora (the series theme), each light and dark following the system.
Colours go through libadwaita's CSS variables in a separate provider, so switching is live."""
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk  # noqa: E402

THEMES = ("system", "aurora")

P = {
    ("aurora", False): dict(bg="#f6f3ff", fg="#1f1a3a", view="#fcfbff", head="#f1edff", side="#f9f8ff",
                            card="#fdfcff", pop="#fbfaff", acc="#7c5cff", accfg="#ffffff",
                            grad="linear-gradient(90deg, #7c5cff, #22b8e6)",
                            win="linear-gradient(135deg, #f6f2ff 0%, #eef8ff 55%, #fff4f8 100%)"),
    ("aurora", True): dict(bg="#0c0e1a", fg="#ecebff", view="#13151f", head="#0e1020", side="#121420",
                           card="#181a25", pop="#161a2e", acc="#a855f7", accfg="#ffffff",
                           grad="linear-gradient(90deg, #a855f7, #22d3ee)",
                           win="radial-gradient(ellipse at 12% -5%, alpha(#22d3ee,0.18), transparent 55%), "
                               "radial-gradient(ellipse at 100% 105%, alpha(#a855f7,0.22), transparent 55%)"),
}

COMMON = """
.navigation-sidebar > row { border-radius: 11px; margin: 1px 6px; }
.lmq-title { font-size: 24px; font-weight: 700; }
.lmq-kicker { font-size: 11px; font-weight: 700; letter-spacing: 1px; opacity: 0.65; }
.lmq-chip { font-size: 11px; font-weight: 700; padding: 2px 9px; border-radius: 99px;
  background: alpha(@accent_bg_color, 0.15); color: @accent_color; }
.lmq-chip.ok { background: alpha(#16a34a, 0.14); color: #15803d; }
.lmq-chip.warn { background: alpha(#d97706, 0.16); color: #b45309; }
.lmq-chip.off { background: alpha(currentColor, 0.10); color: alpha(currentColor, 0.7); }
.lmq-card { padding: 16px 18px; }
.lmq-brand { font-size: 13px; font-weight: 800; line-height: 1.15; }
.lmq-foot { border-top: 1px solid alpha(currentColor, 0.10); padding-top: 4px; }
.lmq-mono { font-family: monospace; font-size: 12px; }
.lmq-mono text { background: transparent; }
.lmq-cmd { padding: 12px 16px; }
.navigation-sidebar > row:selected .lmq-chip { background: alpha(white, 0.25); color: inherit; }
button:disabled { opacity: 0.45; }
"""

DARK_CHIPS = """
.lmq-chip.ok { background: alpha(#4ade80, 0.16); color: #86efac; }
.lmq-chip.warn { background: alpha(#fbbf24, 0.18); color: #fcd34d; }
"""


def _css(name, dark):
    c = P[(name, dark)]
    v = dict(window_bg=c["bg"], window_fg=c["fg"], view_bg=c["view"], view_fg=c["fg"], headerbar_bg=c["head"],
             headerbar_fg=c["fg"], sidebar_bg=c["side"], sidebar_fg=c["fg"], card_bg=c["card"], card_fg=c["fg"],
             popover_bg=c["pop"], popover_fg=c["fg"], dialog_bg=c["pop"], dialog_fg=c["fg"],
             accent_bg=c["acc"], accent_fg=c["accfg"], accent=c["acc"])
    root = ":root {\n" + "".join(f"  --{k.replace('_', '-')}-color: {val};\n" for k, val in v.items()) + "}\n"
    root += "".join(f"@define-color {k}_color {val};\n" for k, val in v.items())
    return root + f"""
window.background {{ background-image: {c['win']}; }}
headerbar {{ background: {c['head']}; box-shadow: inset 0 -1px alpha({c['fg']}, 0.08); }}
.navigation-sidebar > row:selected {{ background-image: {c['grad']}; color: {c['accfg']}; }}
.navigation-sidebar > row:selected image {{ color: {c['accfg']}; }}
button.suggested-action {{ background-image: {c['grad']}; color: {c['accfg']}; }}
"""


class Themes:
    def __init__(self):
        self.name = "aurora"
        self.provider = None
        common = Gtk.CssProvider()
        common.load_from_string(COMMON)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), common,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        Adw.StyleManager.get_default().connect("notify::dark", lambda *_: self._reload())

    def apply(self, name):
        self.name = name if name in THEMES else "aurora"
        self._reload()

    def _reload(self):
        display = Gdk.Display.get_default()
        if self.provider is not None:
            Gtk.StyleContext.remove_provider_for_display(display, self.provider)
            self.provider = None
        dark = Adw.StyleManager.get_default().get_dark()
        css = ("" if self.name == "system" else _css(self.name, dark)) + (DARK_CHIPS if dark else "")
        self.provider = Gtk.CssProvider()
        self.provider.load_from_string(css)
        Gtk.StyleContext.add_provider_for_display(display, self.provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
