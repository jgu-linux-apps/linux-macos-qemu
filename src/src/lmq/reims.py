"""Talks to reims-ctl (Reims vGPU), which creates, boots and manages the macOS VMs.

The app never edits a VM itself: every change goes through a reims-ctl command. It only reads
`reims-ctl list --json` and each VM's vm.toml to show what is there, and parses the text of
`doctor`, `gpus` and `snapshot list`, which have no machine-readable form."""
import os
import re
import shlex
import shutil
import subprocess
import tomllib

INSTALL_URL = "https://github.com/steelbrain/reims-vgpu"
INSTALL_CMD = ("git clone https://github.com/steelbrain/reims-vgpu ~/reims-vgpu && "
               "cd ~/reims-vgpu && ./scripts/install-ctl.sh")
MACOS_VERSIONS = (                      # (slug reims-ctl takes, label)
    ("tahoe", "macOS Tahoe 26"),
    ("sequoia", "macOS Sequoia 15"),
    ("sonoma", "macOS Sonoma 14"),
    ("ventura", "macOS Ventura 13"),
    ("monterey", "macOS Monterey 12"),
    ("big-sur", "macOS Big Sur 11"),
)
RESOLUTIONS = ("1280x800", "1440x900", "1680x1050", "1920x1080", "2560x1440", "3840x2160")
REFRESH_RATES = ("auto", "60", "75", "120", "144")
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,39}$")
RECOVERY_MB = 1000                      # Apple's recovery image, about 1 GB
OFFLINE_GB = "13–20"                    # a full offline installer


def binary():
    """reims-ctl's path, or None. ~/.cargo/bin is not on PATH for apps started from the menu."""
    found = shutil.which("reims-ctl")
    if found:
        return found
    cargo = os.path.expanduser("~/.cargo/bin/reims-ctl")
    return cargo if os.access(cargo, os.X_OK) else None


def env():
    e = dict(os.environ)
    e.pop("CHROME_DESKTOP", None)
    e.setdefault("NO_COLOR", "1")
    return e


def run(args, timeout=60, ctl=None):
    """Runs reims-ctl with args and waits: -> (exit code, stdout + stderr)."""
    ctl = ctl or binary()
    if not ctl:
        return 127, "reims-ctl not found"
    try:
        p = subprocess.run([ctl, *args], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           timeout=timeout, env=env())
    except subprocess.TimeoutExpired:
        return 124, "timeout"
    except OSError as e:
        return 126, str(e)
    return p.returncode, (p.stdout + p.stderr).strip()


def stream(args, on_line, ctl=None, on_start=None):
    """Runs reims-ctl with args, giving each output line (split at \\n and \\r, so progress bars
    come through) to on_line as it comes. on_start gets the Popen (to stop it). Blocks: call it from
    a thread. -> exit code."""
    ctl = ctl or binary()
    if not ctl:
        on_line("reims-ctl not found")
        return 127
    try:
        p = subprocess.Popen([ctl, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, env=env())
    except OSError as e:
        on_line(str(e))
        return 126
    if on_start:
        on_start(p)
    buf = b""
    while True:
        chunk = p.stdout.read1(4096) if hasattr(p.stdout, "read1") else p.stdout.read(4096)
        if not chunk:
            break
        buf += chunk
        parts = re.split(rb"[\r\n]", buf)
        buf = parts.pop()
        for part in parts:
            if part.strip():
                on_line(part.decode(errors="replace").rstrip())
    if buf.strip():
        on_line(buf.decode(errors="replace").rstrip())
    return p.wait()


PERCENT_RE = re.compile(r"(\d{1,3}(?:\.\d+)?)\s?%")


def percent(line):
    """The last percentage in a progress line as 0..1, or None."""
    found = PERCENT_RE.findall(line or "")
    if not found:
        return None
    v = float(found[-1])
    return v / 100 if 0 <= v <= 100 else None


def pretty(args):
    return "reims-ctl " + " ".join(shlex.quote(a) for a in args)


# ---------------------------------------------------------------- reading

def list_vms(text=None):
    """`reims-ctl list --json` -> [{name, dir, state, pid, why?, headless?}]."""
    import json
    if text is None:
        rc, text = run(["list", "--json"], timeout=20)
        if rc != 0:
            return []
    try:
        data = json.loads(text)
    except ValueError:
        return []
    return [v for v in data if isinstance(v, dict) and v.get("name")]


def load_config(vm_dir):
    try:
        with open(os.path.join(vm_dir, "vm.toml"), "rb") as f:
            return tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def summary(cfg, vm_dir=""):
    """The parts of a vm.toml the window shows, with defaults where a key is missing."""
    disp = cfg.get("display") or {}
    gpu = cfg.get("gpu") or {}
    q35 = cfg.get("q35") or {}
    net = cfg.get("network") or {}
    installer = q35.get("installer") or ""
    if installer and vm_dir and not os.path.isabs(installer):
        installer = os.path.join(vm_dir, installer)
    rate = disp.get("refresh_rate")
    if isinstance(rate, float) and rate.is_integer():
        rate = int(rate)
    return {
        "cpus": int(cfg.get("cpus") or 0),
        "memory_mib": int(cfg.get("memory_mib") or 0),
        "disk": cfg.get("disk") or "",
        "graphics": cfg.get("graphics") or "reims-vgpu",
        "displays": int(disp.get("count") or 1),
        "resolution": disp.get("resolution") or "",
        "borderless": bool(disp.get("borderless")),
        "refresh_rate": "auto" if rate in (None, "", 0) else str(rate),
        "gpu": gpu.get("name") or "",
        "audio": bool((cfg.get("audio") or {}).get("enabled", True)),
        "network": bool(net.get("enabled", True)),
        "ssh_port": int(net.get("ssh_port") or 0),
        "installer": installer,
        "cpu_model": q35.get("cpu_model") or "",
        "stop_timeout": int(cfg.get("stop_timeout_secs") or 0),
        "logs": bool((cfg.get("logs") or {}).get("enabled")),
    }


def disk_usage(vm_dir, disk):
    """Bytes the VM's disk file takes on the host now (a qcow2 grows as macOS writes)."""
    if not disk:
        return 0
    path = disk if os.path.isabs(disk) else os.path.join(vm_dir, disk)
    try:
        return os.stat(path).st_blocks * 512
    except OSError:
        return 0


DOCTOR_RE = re.compile(r"^(ok|FAIL|warn|WARN|note)\s+([^:]+):\s?(.*)$")


def parse_doctor(text):
    """`reims-ctl doctor` -> [(ok: bool, what, detail)]. Lines that are not checks continue the
    detail of the check before them."""
    out = []
    for line in text.splitlines():
        m = DOCTOR_RE.match(line.strip())
        if m:
            out.append([m.group(1) == "ok", m.group(2).strip(), m.group(3).strip()])
        elif out and line.strip():
            out[-1][2] = (out[-1][2] + " " + line.strip()).strip()
    return [tuple(x) for x in out]


GPU_RE = re.compile(r"^\s*(\d+)\.\s+(.+?)\s+\[([0-9a-fA-F]+:[0-9a-fA-F]+)\]")


def parse_gpus(text):
    """`reims-ctl gpus` -> [(number, name, pci id)]."""
    return [(int(m.group(1)), m.group(2).strip(), m.group(3))
            for m in (GPU_RE.match(line) for line in text.splitlines()) if m]


def parse_snapshots(text):
    """`reims-ctl snapshot list NAME` -> [{name, taken, space}]. The header row gives the columns:
    names may hold spaces, the time is 19 characters."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("name") and "taken" in line and "space" in line:
            t = line.index("taken")
            s = line.index("space")
            out = []
            for row in lines[i + 1:]:
                if not row.strip() or row.startswith("not in snapshots:"):
                    continue
                out.append({"name": row[:t].rstrip(), "taken": row[t:s].strip(), "space": row[s:].strip()})
            return out
    return []


def parse_memory(text):
    """'8G', '8192M', '8 GiB' -> MiB, or 0."""
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*([GgMm])?(?:i?[Bb])?\s*$", text or "")
    if not m:
        return 0
    n = float(m.group(1))
    return int(n * 1024) if (m.group(2) or "G").lower() == "g" else int(n)


def valid_name(name, taken=()):
    return bool(NAME_RE.match(name or "")) and name not in taken


# ---------------------------------------------------------------- commands

def create_args(name, *, macos="", offline=False, installer="", disk="", cpus=4, memory_gib=8,
                disk_gb=128, gpu="", graphics="reims-vgpu", resolution="1920x1080", refresh="60",
                prev_lang="", audio=True, network=True, ssh_port=0, start=False):
    """The `reims-ctl create` arguments for the wizard's choices."""
    a = ["create", name, "--cpus", str(cpus), "--memory", f"{memory_gib}G", "--graphics", graphics]
    if disk:
        a += ["--disk", disk]
    else:
        a += ["--disk-size", f"{disk_gb}G"]
    if macos:
        a += ["--macos", macos]
        if offline:
            a.append("--offline")
    elif installer:
        a += ["--installer", installer]
    if gpu:
        a += ["--gpu", str(gpu)]
    if graphics == "reims-vgpu":
        if resolution:
            a += ["--resolution", resolution]
        if refresh:
            a += ["--refresh-rate", str(refresh)]
    if prev_lang and macos:
        a += ["--prev-lang", prev_lang]
    if not audio:
        a += ["--audio", "false"]
    if not network:
        a += ["--network", "false"]
    if ssh_port:
        a += ["--ssh-port", str(ssh_port)]
    if start:
        a.append("--start")
    return a


def set_args(name, old, new):
    """`reims-ctl set` arguments for what changed between two summaries, or [] for nothing."""
    a = []
    if new["cpus"] != old["cpus"]:
        a += ["--cpus", str(new["cpus"])]
    if new["memory_mib"] != old["memory_mib"]:
        mib = new["memory_mib"]
        a += ["--memory", f"{mib // 1024}G" if mib % 1024 == 0 else f"{mib}M"]
    if new["graphics"] != old["graphics"]:
        a += ["--graphics", new["graphics"]]
    if new["resolution"] != old["resolution"] and new["resolution"]:
        a += ["--resolution", new["resolution"]]
    if new["refresh_rate"] != old["refresh_rate"]:
        a += ["--refresh-rate", new["refresh_rate"]]
    if new["borderless"] != old["borderless"]:
        a += ["--borderless", "true" if new["borderless"] else "false"]
    if new["audio"] != old["audio"]:
        a += ["--audio", "true" if new["audio"] else "false"]
    if new["network"] != old["network"]:
        a += ["--network", "true" if new["network"] else "false"]
    if new.get("gpu_pick") and new.get("gpu_pick") != old.get("gpu_pick"):
        a += ["--gpu", str(new["gpu_pick"])]
    return ["set", name, *a] if a else []


# ---------------------------------------------------------------- GNOME shortcut

def _apps_dir():
    return os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "applications")


def shortcut_path(name):
    safe = re.sub(r"[^A-Za-z0-9._-]", "-", name)
    return os.path.join(_apps_dir(), f"linux-macos-qemu-vm-{safe}.desktop")


def shortcut_text(name, ctl, icon):
    def q(s):          # Exec quoting from the Desktop Entry spec
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("`", "\\`").replace("$", "\\$") + '"'
    return ("[Desktop Entry]\nType=Application\n"
            f"Name=macOS {name}\nComment=Start the {name} macOS VM (Reims vGPU)\n"
            f"Exec={q(ctl)} start {q(name)}\nIcon={icon}\nTerminal=false\n"
            "Categories=System;Emulator;\nStartupNotify=false\n")


def write_shortcut(name, ctl, icon):
    path = shortcut_path(name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(shortcut_text(name, ctl, icon))
    os.chmod(path, 0o755)
    return path


def remove_shortcut(name):
    try:
        os.remove(shortcut_path(name))
        return True
    except OSError:
        return False


def short_gpu(name):
    """'NVIDIA GeForce RTX 4050 Laptop GPU' -> 'RTX 4050 Laptop GPU', so it fits a combo row."""
    for prefix in ("NVIDIA GeForce ", "NVIDIA ", "AMD Radeon ", "Intel(R) "):
        if name.startswith(prefix):
            return name[len(prefix):]
    return name
