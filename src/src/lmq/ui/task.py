"""A dialog that runs one reims-ctl command and shows its output live (create, insert, snapshots...)."""
import signal
import threading

from gi.repository import Adw, GLib, Gtk

from .. import reims
from ..i18n import _


class TaskDialog(Adw.Dialog):
    """Runs `reims-ctl args` in a thread. on_done(ok, output) runs on the main loop when it ends.
    Stop sends Ctrl-C (SIGINT), which reims-ctl handles, leaving the VM as it was."""

    def __init__(self, parent, title, args, on_done=None, stoppable=True):
        super().__init__(title=title, content_width=640, content_height=420, can_close=False)
        self.args = args
        self.on_done = on_done
        self.proc = None
        self.lines = []
        self.finished = False

        head = Adw.HeaderBar(show_end_title_buttons=False, show_start_title_buttons=False)
        self.b_stop = Gtk.Button(label=_("Przerwij"))
        self.b_stop.add_css_class("destructive-action")
        self.b_stop.set_visible(stoppable)
        self.b_stop.connect("clicked", self._stop)
        self.b_close = Gtk.Button(label=_("Zamknij"))
        self.b_close.add_css_class("suggested-action")
        self.b_close.set_visible(False)
        self.b_close.connect("clicked", lambda *_a: self.close())
        head.pack_start(self.b_stop)
        head.pack_end(self.b_close)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=14, margin_bottom=16,
                      margin_start=18, margin_end=18)
        cmd = Gtk.Label(label=reims.pretty(args), xalign=0, wrap=True, selectable=True)
        cmd.add_css_class("lmq-mono")
        cmd.add_css_class("dim-label")
        self.status = Gtk.Label(label=_("Pracuję…"), xalign=0, wrap=True)
        self.status.add_css_class("heading")
        self.bar = Gtk.ProgressBar()
        self.view = Gtk.TextView(editable=False, monospace=True, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR,
                                 top_margin=8, bottom_margin=8, left_margin=10, right_margin=10)
        sc = Gtk.ScrolledWindow(vexpand=True)
        sc.add_css_class("card")
        sc.set_child(self.view)
        self.scroller = sc
        for w in (cmd, self.status, self.bar, sc):
            box.append(w)
        tv = Adw.ToolbarView()
        tv.add_top_bar(head)
        tv.set_content(box)
        self.set_child(tv)

        self.pulse = GLib.timeout_add(140, self._pulse)
        self.fraction = None
        self.present(parent)
        threading.Thread(target=self._work, daemon=True).start()

    def _pulse(self):
        if self.fraction is None:
            self.bar.pulse()
        return True

    def _work(self):
        rc = reims.stream(self.args, lambda line: GLib.idle_add(self._line, line), on_start=self._started)
        GLib.idle_add(self._end, rc)

    def _started(self, proc):
        self.proc = proc

    def _line(self, line):
        self.lines.append(line)
        self.status.set_label(line if len(line) < 160 else line[:157] + "…")
        f = reims.percent(line)
        if f is not None:
            self.fraction = f
            self.bar.set_fraction(f)
        buf = self.view.get_buffer()
        buf.insert(buf.get_end_iter(), line + "\n")
        adj = self.scroller.get_vadjustment()
        GLib.idle_add(lambda: adj.set_value(adj.get_upper()) and False)
        return False

    def _stop(self, *_a):
        if self.proc and self.proc.poll() is None:
            self.proc.send_signal(signal.SIGINT)
            self.status.set_label(_("Przerywam…"))
            self.b_stop.set_sensitive(False)

    def _end(self, rc):
        self.finished = True
        GLib.source_remove(self.pulse)
        ok = rc == 0
        self.bar.set_fraction(1.0 if ok else self.bar.get_fraction())
        if ok:
            self.status.set_label(_("Gotowe."))
        else:
            self.status.set_label(_("Nie udało się (kod {rc}).").format(rc=rc))
            self.status.add_css_class("error")
        self.b_stop.set_visible(False)
        self.b_close.set_visible(True)
        self.set_can_close(True)
        if self.on_done:
            self.on_done(ok, "\n".join(self.lines))
        if ok:
            GLib.timeout_add(900, lambda: (self.close(), False)[1])
        return False
