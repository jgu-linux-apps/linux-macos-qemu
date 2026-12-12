"""Starting, watching and stopping QEMU processes.

A VM runs in its own systemd user scope with a memory cap (RAM of the VM + QEMU overhead), so a runaway
VM cannot push the laptop into OOM. The VM keeps running when the app window closes."""
import os
import shlex
import shutil
import signal
import subprocess
import time

from . import host, qmp
from .vm import RUNTIME_DIR

QEMU_OVERHEAD_MIB = 1536
_procs = {}            # vm id -> Popen (to reap the child; the state itself comes from /proc)


def scope_prefix(vm, systemd_run=None):
    systemd_run = shutil.which("systemd-run") if systemd_run is None else systemd_run
    if not systemd_run:
        return []
    return [systemd_run, "--user", "--scope", "--quiet", "--collect",
            f"--unit=lmq-{vm.id}-{int(time.time())}",
            "-p", f"MemoryMax={vm.ram_mib + QEMU_OVERHEAD_MIB}M"]


def pid_of(vm):
    """The PID of this VM's QEMU process, or None."""
    try:
        with open(vm.pid_path, encoding="ascii") as f:
            pid = int(f.read().strip())
    except (OSError, ValueError):
        pid = None
    if pid and _is_ours(pid, vm):
        return pid
    for p in host.running_vms():                    # pidfile missing (e.g. after a crash): look by name
        if _is_ours(p["pid"], vm):
            return p["pid"]
    return None


def _is_ours(pid, vm):
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return f"process=lmq-{vm.id}".encode() in f.read()
    except OSError:
        return False


def state(vm):
    """'running' | 'paused' | 'stopped'"""
    p = _procs.get(vm.id)
    if p is not None and p.poll() is not None:
        _procs.pop(vm.id, None)
    pid = pid_of(vm)
    if not pid:
        return "stopped"
    try:
        st = qmp.execute(vm.qmp_path, "query-status", timeout=0.5)
        if st.get("status") == "paused":
            return "paused"
    except qmp.QMPError:
        pass
    return "running"


def start(vm, smc_key=""):
    os.makedirs(RUNTIME_DIR, exist_ok=True)
    for stale in (vm.qmp_path, vm.pid_path):
        try:
            os.remove(stale)
        except OSError:
            pass
    argv = scope_prefix(vm) + vm.command(host.qemu_binary() or "qemu-system-x86_64", smc_key=smc_key)
    log = open(vm.log_path, "w", encoding="utf-8")
    log.write("$ " + pretty(_redact(argv)) + "\n\n")
    log.flush()
    env = dict(os.environ)
    env.pop("CHROME_DESKTOP", None)
    p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                         start_new_session=True, env=env)
    log.close()
    _procs[vm.id] = p
    return p


def _redact(argv):
    return [a.split("osk=")[0] + "osk=…" if "osk=" in a else a for a in argv]


def pretty(argv):
    """A copyable shell command, one option per line."""
    out = [shlex.quote(argv[0])]
    for a in argv[1:]:
        if a.startswith("-"):
            out.append(shlex.quote(a))
        else:
            out[-1] += " " + shlex.quote(a)
    return " \\\n  ".join(out)


def shutdown(vm):
    """Ask macOS to shut down (ACPI power button)."""
    qmp.execute(vm.qmp_path, "system_powerdown")


def force_stop(vm):
    try:
        qmp.execute(vm.qmp_path, "quit")
        return
    except qmp.QMPError:
        pass
    pid = pid_of(vm)
    if pid:
        os.kill(pid, signal.SIGTERM)


def log_tail(vm, lines=200):
    try:
        with open(vm.log_path, encoding="utf-8", errors="replace") as f:
            return "".join(f.readlines()[-lines:])
    except OSError:
        return ""
