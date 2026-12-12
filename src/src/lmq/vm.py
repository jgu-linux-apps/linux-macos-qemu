"""Virtual machines: settings in ~/.local/share/linux-macos-qemu/vms/<id>/vm.json and the QEMU command line.

The macOS image (and optionally an own OpenCore image or SMC key) comes from the user. The only download is
the automatic OpenCore (see opencore.py), after the user's consent."""
import hashlib
import json
import os
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass, field, fields

from . import host
from .i18n import _

DATA_DIR = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "linux-macos-qemu")
VMS_DIR = os.path.join(DATA_DIR, "vms")
RUNTIME_DIR = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or DATA_DIR, "linux-macos-qemu")

# macOS needs an Intel CPU identity. vendor=GenuineIntel also makes this work on AMD hosts without AMD kernel
# patches, as long as the model is an emulated one (not "host").
_COMMON = "kvm=on,vendor=GenuineIntel,+invtsc,vmware-cpuid-freq=on"
CPU_PRESETS = {
    "haswell": ("Haswell-noTSX (macOS 13+, AVX2)",
                f"Haswell-noTSX,{_COMMON},+ssse3,+sse4.2,+popcnt,+avx,+avx2,+aes,+xsave,+xsaveopt,check"),
    "penryn": ("Penryn (najbardziej zgodny, bez AVX2)",
               f"Penryn,{_COMMON},+ssse3,+sse4.2,+popcnt,+avx,+aes,+xsave,+xsaveopt,check"),
    "host": ("host (szybszy; na AMD wymaga łatek AMD w OpenCore)", f"host,{_COMMON}"),
    "custom": ("Własny", ""),
}
CORE_CHOICES = (2, 4, 8)          # macOS is happiest with powers of two
NET_MODELS = ("virtio-net-pci", "vmxnet3", "e1000-82545em")
SMC_KEY_RE = re.compile(r"^[\x20-\x7e]{64}$")


def _q(value):
    """QEMU option values separate keys with commas; a literal comma is written twice."""
    return str(value).replace(",", ",,")


def default_cpu_preset(flags=None):
    flags = host.cpu_info()["flags"] if flags is None else flags
    return "haswell" if "avx2" in flags else "penryn"


def slugify(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return (s or "vm")[:32]


@dataclass
class VM:
    id: str
    name: str
    ram_mib: int = 4096
    cores: int = 4
    cpu_preset: str = "haswell"
    cpu_custom: str = ""
    opencore_auto: bool = True         # the app builds OpenCore.img in the VM folder (see opencore.py)
    opencore: str = ""                 # own OpenCore image (.qcow2 or raw), used when opencore_auto is off
    opencore_version: str = ""         # version of the auto-built image
    smbios: dict = field(default_factory=dict)   # serial, mlb, uuid, rom (hex) of the auto-built image
    verbose_boot: bool = True          # macOS boot messages (-v), useful until the first install works
    installer: str = ""                # user's macOS installer / recovery image
    installer_attached: bool = True
    disk: str = ""                     # system disk; empty -> <vm dir>/disk.qcow2
    disk_owned: bool = True            # created by the app (only then may "Remove" delete it)
    disk_size_gb: int = 64
    ssh_port: int = 2222
    net_model: str = "virtio-net-pci"
    width: int = 1920
    height: int = 1080
    notes: str = ""
    extra_args: list = field(default_factory=list)

    # ---- paths
    @property
    def dir(self):
        return os.path.join(VMS_DIR, self.id)

    @property
    def disk_path(self):
        return self.disk or os.path.join(self.dir, "disk.qcow2")

    @property
    def auto_opencore_path(self):
        return os.path.join(self.dir, "OpenCore.img")

    @property
    def opencore_path(self):
        return self.auto_opencore_path if self.opencore_auto else self.opencore

    @property
    def vars_path(self):
        return os.path.join(self.dir, "OVMF_VARS.fd")

    @property
    def log_path(self):
        return os.path.join(self.dir, "qemu.log")

    @property
    def pid_path(self):
        return os.path.join(RUNTIME_DIR, self.id + ".pid")

    @property
    def qmp_path(self):
        return os.path.join(RUNTIME_DIR, self.id + ".qmp")

    # ---- storage
    def save(self):
        os.makedirs(self.dir, exist_ok=True)
        tmp = os.path.join(self.dir, "vm.json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(asdict(self), f, indent=2, ensure_ascii=False)
        os.replace(tmp, os.path.join(self.dir, "vm.json"))

    @classmethod
    def from_dict(cls, d):
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in known})

    # ---- checks
    def problems(self, ovmf=None, qemu=None):
        """Things that stop the VM from starting (a list of messages)."""
        out = []
        qemu = host.qemu_binary() if qemu is None else qemu
        if not qemu:
            out.append(_("Brak QEMU: zainstaluj pakiet qemu-system-x86."))
        code, _vars = ovmf or host.ovmf_pair()
        if not code:
            out.append(_("Brak firmware OVMF: zainstaluj pakiet ovmf."))
        if not self.opencore_auto:
            if not self.opencore:
                out.append(_("Nie wybrano obrazu OpenCore."))
            elif not os.path.isfile(self.opencore):
                out.append(_("Nie ma pliku OpenCore: {path}").format(path=self.opencore))
        if self.installer_attached and self.installer and not os.path.isfile(self.installer):
            out.append(_("Nie ma pliku obrazu macOS: {path}").format(path=self.installer))
        if not os.path.isfile(self.disk_path):
            out.append(_("Nie ma dysku systemowego: {path}").format(path=self.disk_path))
        if self.cpu_preset == "custom" and not self.cpu_custom.strip():
            out.append(_("Wybrano własny model CPU, ale pole jest puste."))
        return out

    def cpu_arg(self, host_flags=None):
        if self.cpu_preset == "custom":
            return self.cpu_custom.strip()
        arg = CPU_PRESETS.get(self.cpu_preset, CPU_PRESETS["penryn"])[1]
        flags = host.cpu_info()["flags"] if host_flags is None else host_flags
        if self.cpu_preset == "haswell" and flags and "pcid" not in flags:
            arg += ",-pcid"            # AMD hosts have no PCID: QEMU warns for every CPU otherwise
        return arg

    def command(self, qemu="qemu-system-x86_64", ovmf_code=None, smc_key=""):
        """The full QEMU argv (a list; never passed through a shell)."""
        ovmf_code = ovmf_code or host.ovmf_pair()[0] or "/usr/share/OVMF/OVMF_CODE_4M.fd"
        mac = "52:54:00:" + ":".join(f"{b:02x}" for b in hashlib.sha1(self.id.encode()).digest()[:3])
        argv = [
            qemu,
            "-name", f"{_q(self.name)},process=lmq-{self.id}",
            "-enable-kvm",
            "-machine", "q35,accel=kvm",
            "-m", f"{self.ram_mib}M",
            "-cpu", self.cpu_arg(),
            "-smp", f"{self.cores},cores={self.cores},sockets=1,threads=1",
            "-device", "qemu-xhci,id=xhci",
            "-device", "usb-kbd,bus=xhci.0",
            "-device", "usb-tablet,bus=xhci.0",
            "-smbios", "type=2",
            "-drive", f"if=pflash,format=raw,readonly=on,file={_q(ovmf_code)}",
            "-drive", f"if=pflash,format=raw,file={_q(self.vars_path)}",
            "-device", "ich9-ahci,id=sata",
            # OpenCore is opened read-only through a throw-away overlay, so the user's image never changes
            "-drive", f"id=OpenCoreBoot,if=none,snapshot=on,format={host.image_format(self.opencore_path)},"
                      f"file={_q(self.opencore_path)}",
            "-device", "ide-hd,bus=sata.2,drive=OpenCoreBoot,bootindex=1",
        ]
        if self.installer_attached and self.installer:
            # the installer is never written to: a compressed .dmg is read-only anyway, a raw image gets a
            # throw-away overlay
            fmt = host.image_format(self.installer)
            ro = "readonly=on" if fmt == "dmg" else "snapshot=on"
            argv += ["-drive", f"id=InstallMedia,if=none,{ro},format={fmt},file={_q(self.installer)}",
                     "-device", "ide-hd,bus=sata.3,drive=InstallMedia"]
        argv += [
            "-drive", f"id=MacHDD,if=none,format={host.image_format(self.disk_path)},file={_q(self.disk_path)}",
            "-device", "ide-hd,bus=sata.4,drive=MacHDD",
            "-netdev", f"user,id=net0,hostfwd=tcp:127.0.0.1:{int(self.ssh_port)}-:22",
            "-device", f"{self.net_model},netdev=net0,id=net0,mac={mac}",
            "-device", "vmware-svga",
            "-display", "gtk,zoom-to-fit=on",
            "-qmp", f"unix:{_q(self.qmp_path)},server=on,wait=off",
            "-pidfile", self.pid_path,
        ]
        if smc_key:
            argv += ["-device", f"isa-applesmc,osk={smc_key}"]
        return argv + [str(a) for a in self.extra_args]


def load_all():
    vms = []
    try:
        names = sorted(os.listdir(VMS_DIR))
    except OSError:
        return vms
    for n in names:
        try:
            with open(os.path.join(VMS_DIR, n, "vm.json"), encoding="utf-8") as f:
                v = VM.from_dict(json.load(f))
            v.id = n
            vms.append(v)
        except (OSError, ValueError, TypeError):
            continue
    return vms


def unique_id(name, existing):
    base, i = slugify(name), 2
    out = base
    while out in existing or os.path.exists(os.path.join(VMS_DIR, out)):
        out, i = f"{base}-{i}", i + 1
    return out


def free_ssh_port(vms, start=2222):
    used = {v.ssh_port for v in vms}
    p = start
    while p in used:
        p += 1
    return p


def create(vm, ovmf_vars=None, run=subprocess.run):
    """Make the VM folder: an own copy of the OVMF variables and (when the app owns it) a new growable disk."""
    os.makedirs(vm.dir, exist_ok=True)
    src = ovmf_vars or host.ovmf_pair()[1]
    if not src:
        raise RuntimeError(_("Brak firmware OVMF: zainstaluj pakiet ovmf."))
    shutil.copyfile(src, vm.vars_path)
    if vm.disk_owned and not os.path.exists(vm.disk_path):
        qimg = host.qemu_img()
        if not qimg:
            raise RuntimeError(_("Brak qemu-img: zainstaluj pakiet qemu-utils."))
        r = run([qimg, "create", "-f", "qcow2", vm.disk_path, f"{int(vm.disk_size_gb)}G"],
                capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("qemu-img: " + (r.stderr or r.stdout).strip())
    vm.save()
    return vm


def remove(vm):
    """Delete the VM folder (settings, firmware variables, log and the app's own disk).
    The user's images (OpenCore, installer, an existing disk) live outside and are never touched."""
    if os.path.realpath(vm.dir).startswith(os.path.realpath(VMS_DIR) + os.sep):
        shutil.rmtree(vm.dir, ignore_errors=True)
