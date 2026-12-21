"""Talks to reims-ctl (Reims vGPU), which creates, boots and manages the macOS VMs.

The app never edits a VM itself: every change goes through a reims-ctl command. It only reads
`reims-ctl list --json` and each VM's vm.toml to show what is there, and parses the text of
`doctor`, `gpus` and `snapshot list`, which have no machine-readable form."""
import errno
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


START_STAGES = (               # words in `reims-ctl start` output -> what the progress line says
    ("window", "Czekam na okno maszyny"),
    ("started", "Maszyna wystartowała"),
    ("download", "Pobieram"),
    ("opencore", "Przygotowuję OpenCore"),
    ("convert", "Przygotowuję dysk"),
    ("qemu", "Uruchamiam QEMU"),
    ("gpu", "Przygotowuję GPU"),
    ("vulkan", "Przygotowuję GPU"),
    ("scope", "Uruchamiam QEMU"),
)


def start_stage(line):
    """A short Polish label for a start's output line (translated by the caller), or None."""
    low = (line or "").lower()
    for word, label in START_STAGES:
        if word in low:
            return label
    return None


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
        "forwards": [forward_spec(f) for f in net.get("forwards") or [] if isinstance(f, dict)],
        "usb": [u for u in cfg.get("usb") or [] if isinstance(u, dict) and u.get("id")],
        "host_disks": [d for d in cfg.get("host_disk") or [] if isinstance(d, dict) and d.get("path")],
        "extra_args": [str(a) for a in cfg.get("extra_args") or []],
        "share": find_share(cfg.get("extra_args") or []),
    }


# ---------------------------------------------------------------- shared folder (virtio-9p)
# reims-ctl has no shared folder of its own, so it goes through `set --extra-args`, which replaces
# every extra argument: the user's own ones are read from vm.toml and passed on unchanged.

SHARE_ID = "lmqshare"                    # marks the app's own -virtfs among the extra arguments
SHARE_TAG = "shared"                     # mount_9p puts it at /Volumes/shared
SHARE_SETUP = "macos-setup.sh"           # written into the folder, run once in macOS
SHARE_MARK = "# Linux macOS QEMU shared folder setup"
SHARE_CMD = f"sudo mount_9p {SHARE_TAG} && sudo sh /Volumes/{SHARE_TAG}/{SHARE_SETUP}"
SHARE_SCRIPT = f"""#!/bin/sh
{SHARE_MARK}
# Run once in macOS. It adds a LaunchDaemon that mounts the folder at every start of macOS.
# To undo it: sudo rm /Library/LaunchDaemons/io.github.jgu.lmq-shared.plist
[ "$(uname)" = Darwin ] || {{ echo "Run this in macOS."; exit 1; }}
[ "$(id -u)" = 0 ] || {{ echo "Run this with sudo."; exit 1; }}
TAG={SHARE_TAG}
VOL=/Volumes/$TAG
PLIST=/Library/LaunchDaemons/io.github.jgu.lmq-shared.plist
WHO="${{SUDO_USER:-root}}"
OUT=$(mktemp /tmp/lmq-setup.XXXXXX) || exit 1
say() {{ echo "$*" | tee -a "$OUT"; }}
mounted() {{ mount | grep -q " on $VOL "; }}
# As the Mac's user: make a file, then change it in place. macOS sees the folder's files as another
# user's, so the second step fails unless ownership is ignored on the volume.
can_create() {{ sudo -u "$WHO" sh -c 'echo a > "$1"' sh "$T" 2>> "$OUT"; }}
can_edit() {{ sudo -u "$WHO" sh -c 'echo b >> "$1"' sh "$T" 2>> "$OUT"; }}

say "setup 2, macOS $(sw_vers -productVersion)"
mounted || mount_9p "$TAG" || {{ echo "The folder is not there: is it shared in the app?"; exit 1; }}
T="$VOL/.lmq-test-$$"
EXTRA=
if can_create; then
  say "create a file: OK"
  if can_edit; then
    say "change it in place: OK"
  else
    say "change it in place: FAILED, trying noowners"
    mount -u -o noowners "$VOL" >> "$OUT" 2>&1; say "mount -u -o noowners: exit $?"
    mounted || {{ say "the update unmounted the folder"; mount_9p "$TAG" >> "$OUT" 2>&1; }}
    if can_edit; then
      say "change it in place with noowners: OK"
      EXTRA="/sbin/mount -u -o noowners $VOL;"
    else
      say "change it in place with noowners: FAILED"
    fi
  fi
else
  say "create a file: FAILED (as expected when the folder is read only)"
fi
rm -f "$T" 2>/dev/null

cat > "$PLIST" <<END
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>io.github.jgu.lmq-shared</string>
<key>RunAtLoad</key><true/>
<key>ProgramArguments</key><array>
<string>/bin/sh</string><string>-c</string>
<string>for i in 1 2 3 4 5; do if /sbin/mount | /usr/bin/grep -q " on $VOL " || /sbin/mount_9p $TAG; then $EXTRA exit 0; fi; sleep 3; done; exit 0</string>
</array></dict></plist>
END
[ -s "$PLIST" ] || {{ echo "Could not write $PLIST"; exit 1; }}
chown root:wheel "$PLIST"; chmod 644 "$PLIST"
launchctl bootout system "$PLIST" 2>/dev/null
launchctl bootstrap system "$PLIST" && say "automatic mount at every start: OK"
{{ mount | grep " on $VOL "; id "$WHO"; ls -lan "$VOL" | head -20; }} >> "$OUT" 2>&1
cat "$OUT" 2>/dev/null > "$VOL/macos-setup.log"
rm -f "$OUT"
if [ "$WHO" != root ]; then
  sudo -u "$WHO" sh -c '[ -e ~/Desktop/Shared ] || [ -L ~/Desktop/Shared ] || ln -s "$1" ~/Desktop/Shared' sh "$VOL"
fi
open "$VOL"
"""


def _qemu_opts(text):
    """'local,path=/a,,b,readonly=on' -> {'path': '/a,b', 'readonly': 'on'} (QEMU doubles commas)."""
    parts = [p.replace("\0", ",") for p in text.replace(",,", "\0").split(",")]
    return dict(p.split("=", 1) for p in parts if "=" in p)


def _is_share(args, i):
    return (args[i] == "-virtfs" and i + 1 < len(args)
            and _qemu_opts(str(args[i + 1])).get("id") == SHARE_ID)


def find_share(extra_args):
    """The app's shared folder among a VM's extra arguments -> {path, readonly} or None."""
    for i in range(len(extra_args)):
        if _is_share(extra_args, i):
            o = _qemu_opts(str(extra_args[i + 1]))
            return {"path": o.get("path", ""), "readonly": o.get("readonly") == "on"}
    return None


def share_args(name, extra_args, share):
    """`set` arguments that make `share` ({path, readonly} or None) the VM's one shared folder and
    keep every other extra argument."""
    keep, i = [], 0
    while i < len(extra_args):
        if _is_share(extra_args, i):
            i += 2
        else:
            keep.append(str(extra_args[i]))
            i += 1
    if share:
        # mapped-xattr keeps macOS owners in extended attributes; exFAT and the like have none
        model = "mapped-xattr" if has_xattrs(share["path"]) else "none"
        opt = (f"local,id={SHARE_ID},path={share['path'].replace(',', ',,')},mount_tag={SHARE_TAG},"
               f"security_model={model}")
        keep += ["-virtfs", opt + (",readonly=on" if share["readonly"] else "")]
    return ["set", name, "--extra-args=" + shlex.join(keep)]


def has_xattrs(path):
    try:
        os.getxattr(path, "user.virtfs.uid")
    except OSError as e:
        return e.errno not in (errno.ENOTSUP, errno.EOPNOTSUPP)
    return True


def write_share_script(folder, only_refresh=False):
    """Writes the macOS setup script into the folder, never over someone else's file. only_refresh:
    just replace an older one of ours. -> '' or what failed."""
    script = os.path.join(folder, SHARE_SETUP)
    try:
        if os.path.lexists(script):
            if os.path.islink(script):
                return f"{SHARE_SETUP}: another file has this name"
            with open(script, encoding="utf-8", errors="replace") as f:
                now = f.read(20000)
            if SHARE_MARK not in now[:200]:
                return f"{SHARE_SETUP}: another file has this name"
            if now == SHARE_SCRIPT:
                return ""
        elif only_refresh:
            return ""
        with open(script, "w", encoding="utf-8") as f:
            f.write(SHARE_SCRIPT)
    except OSError as e:
        return str(e)
    return ""


def share_prepare(path, readonly):
    """Readies a folder for macOS: the setup script, and (read and write) write access for macOS's
    user, who has another user number than the Linux one, so is "other" to these files. -> '' or
    what failed."""
    real = os.path.realpath(path)
    failed = write_share_script(real)
    problems = [failed] if failed else []
    if not readonly:
        try:
            p = subprocess.run(["setfacl", "-R", "-P", "-m", "o::rwX,d:o::rwX", "--", real],
                               capture_output=True, text=True, timeout=120)
            if p.returncode != 0:
                problems.append((p.stderr or "setfacl").strip().splitlines()[0])
        except (OSError, subprocess.TimeoutExpired) as e:
            problems.append(str(e))
    return "\n".join(problems)


def share_problem(path, readonly=False, home=None):
    """Why this folder can't be shared: 'missing', 'broad' (holds the whole home folder or a hidden
    settings folder), 'system', 'access', or '' when it can."""
    real = os.path.realpath(path)
    home = os.path.realpath(home or os.path.expanduser("~"))
    if not os.path.isdir(real):
        return "missing"
    if os.path.commonpath([real, home]) == real:
        return "broad"
    if os.path.commonpath([real, home]) == home:
        if os.path.relpath(real, home).startswith("."):
            return "broad"
    elif not real.startswith(("/media/", "/mnt/", "/run/media/", "/srv/", "/home/", "/tmp/")):
        return "system"
    if not os.access(real, os.R_OK | os.X_OK | (0 if readonly else os.W_OK)):
        return "access"
    return ""


def forward_spec(f):
    """A vm.toml [[network.forwards]] table as `set --forward` spells it: tcp:127.0.0.1:2222-:22."""
    proto = f.get("protocol") or "tcp"
    bind = "0.0.0.0" if f.get("bind") == "all" else "127.0.0.1"
    return f"{proto}:{bind}:{int(f.get('host_port') or 0)}-{f.get('guest_addr') or ''}:{int(f.get('guest_port') or 0)}"


FORWARD_RE = re.compile(r"^(tcp|udp):(127\.0\.0\.1|0\.0\.0\.0):(\d{1,5})-([0-9.]*):(\d{1,5})$")


def parse_forward(spec):
    """'tcp:0.0.0.0:1445-:445' -> {protocol, everywhere, host_port, guest_port} or None."""
    m = FORWARD_RE.match(spec or "")
    if not m or not (0 < int(m.group(3)) < 65536 and 0 < int(m.group(5)) < 65536):
        return None
    return {"protocol": m.group(1), "everywhere": m.group(2) == "0.0.0.0", "host_port": int(m.group(3)),
            "guest_port": int(m.group(5))}


def make_forward(protocol, host_port, guest_port, everywhere=False):
    return f"{protocol}:{'0.0.0.0' if everywhere else '127.0.0.1'}:{int(host_port)}-:{int(guest_port)}"


def forward_args(name, forwards):
    """`set` arguments that make the VM's forwards exactly `forwards`."""
    a = ["set", name]
    for f in forwards or ["none"]:
        a += ["--forward", f]
    return a


USB_RE = re.compile(r"^\s*(\d+)\.\s+(.+?)\s+\[([0-9a-fA-F]{4}:[0-9a-fA-F]{4})\](?:\s+(.*))?$")


def parse_usb(text):
    """`reims-ctl usb` -> [{number, name, id, notes}] (the host's devices)."""
    out = []
    for line in text.splitlines():
        m = USB_RE.match(line)
        if m:
            out.append({"number": int(m.group(1)), "name": m.group(2).strip(), "id": m.group(3).lower(),
                        "notes": (m.group(4) or "").strip()})
    return out


def give_args(name, usb_ids, disk_paths):
    """The commands that give VM `name` these USB devices and whole disks: one `usb` and one `disks` call."""
    out = []
    if usb_ids:
        a = ["usb", name]
        for u in usb_ids:
            a += ["--add", u]
        out.append(a)
    if disk_paths:
        a = ["disks", name]
        for d in disk_paths:
            a += ["--add", d]
        out.append(a)
    return out


def usb_is_input(dev):
    """A keyboard or mouse: given to the guest, it stops working on the host while the VM runs."""
    notes = dev.get("notes", "").lower()
    return "keyboard" in notes or "mouse" in notes


DISK_RE = re.compile(r"^\s*(\d+)\.\s+(.+?)\s{2,}(/dev/\S+)(?:\s+\((.*)\))?\s*$")


def parse_disks(text):
    """`reims-ctl disks` -> [{number, name, path, notes, usable}] (the host's whole disks)."""
    out = []
    for line in text.splitlines():
        m = DISK_RE.match(line)
        if m:
            notes = (m.group(4) or "").strip()
            low = notes.lower()
            out.append({"number": int(m.group(1)), "name": m.group(2).strip(), "path": m.group(3), "notes": notes,
                        "usable": not any(w in low for w in ("mounted", "swap", "lvm", "luks", "raid",
                                                            "holds", "in use"))})
    return out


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
                prev_lang="", audio=True, network=True, ssh_port=0):
    """The `reims-ctl create` arguments for the wizard's choices. Never --start: a new VM stays stopped
    until the user starts it (after giving it its USB devices and disks)."""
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
    if new.get("displays", 1) != old.get("displays", 1):
        a += ["--displays", str(new["displays"])]
    if new.get("ssh_port", 0) != old.get("ssh_port", 0):
        a += ["--ssh-port", str(new["ssh_port"])]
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
