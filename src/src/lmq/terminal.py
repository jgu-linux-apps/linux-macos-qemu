"""Runs a command in a terminal window of the desktop (reims-ctl view, reims-ctl update). No GTK."""
import shlex
import shutil
import subprocess


def terminal_argv(argv, which=None):
    """argv run in a terminal window that stays open after it ends (so its last words can be read), or None
    when no terminal is found. which: shutil.which, replaceable in tests."""
    which = which or shutil.which
    script = shlex.join(argv) + '; echo; read -r -p "Enter…" _'
    inner = ["bash", "-c", script]
    for exe, pre in (("xdg-terminal-exec", []), ("ptyxis", ["--"]), ("kgx", ["--"]), ("gnome-terminal", ["--"]),
                     ("konsole", ["-e"]), ("xterm", ["-e"]), ("x-terminal-emulator", ["-e"])):
        path = which(exe)
        if path:
            return [path, *pre, *inner]
    return None


def open_in_terminal(argv):
    """Runs argv in a new terminal window. -> True when a terminal was started."""
    from . import reims
    cmd = terminal_argv(argv)
    if not cmd:
        return False
    try:
        subprocess.Popen(cmd, env=reims.env(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return False
    return True
