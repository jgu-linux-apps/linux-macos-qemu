"""Read-only facts about the host: KVM, CPU, memory, firmware, other running virtual machines."""
import os
import shutil

from .i18n import _

GIB = 1024 ** 3
MIB = 1024 ** 2
HOST_RESERVE_GIB = 4          # RAM that must stay free for the host after the VM gets its share

OVMF_CANDIDATES = (
    ("/usr/share/OVMF/OVMF_CODE_4M.fd", "/usr/share/OVMF/OVMF_VARS_4M.fd"),
    ("/usr/share/OVMF/OVMF_CODE.fd", "/usr/share/OVMF/OVMF_VARS.fd"),
    ("/usr/share/edk2/ovmf/OVMF_CODE.fd", "/usr/share/edk2/ovmf/OVMF_VARS.fd"),
)


def qemu_binary():
    return shutil.which("qemu-system-x86_64")


def qemu_img():
    return shutil.which("qemu-img")


MSR_PARAM = "/sys/module/kvm/parameters/ignore_msrs"
MSR_FIX = "echo 1 | sudo tee /sys/module/kvm/parameters/ignore_msrs"


def msrs_ignored(path=MSR_PARAM):
    """macOS reads model-specific registers KVM does not emulate. With ignore_msrs=N the guest gets a fault
    and resets right after the boot loader hands over (endless reboot loop). None when unknown."""
    try:
        with open(path, encoding="ascii") as f:
            return f.read().strip().upper() in ("Y", "1")
    except OSError:
        return None


def kvm_status():
    """(ok, message)"""
    if not os.path.exists("/dev/kvm"):
        return False, _("Brak /dev/kvm: włącz wirtualizację (VT-x / AMD-V) w BIOS-ie.")
    if not os.access("/dev/kvm", os.R_OK | os.W_OK):
        return False, _("Brak dostępu do /dev/kvm: dodaj użytkownika do grupy kvm.")
    return True, _("KVM dostępny")


def cpu_info(path="/proc/cpuinfo"):
    """{'vendor': 'AuthenticAMD'|'GenuineIntel'|..., 'model': str, 'flags': set, 'threads': int}"""
    vendor, model, flags, threads = "", "", set(), 0
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                key, _, val = line.partition(":")
                key, val = key.strip(), val.strip()
                if key == "processor":
                    threads += 1
                elif key == "vendor_id" and not vendor:
                    vendor = val
                elif key == "model name" and not model:
                    model = val
                elif key == "flags" and not flags:
                    flags = set(val.split())
    except OSError:
        pass
    return {"vendor": vendor, "model": model, "flags": flags, "threads": threads or os.cpu_count() or 1}


def meminfo(path="/proc/meminfo"):
    """{'total': bytes, 'available': bytes}"""
    out = {"total": 0, "available": 0}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                key, _, val = line.partition(":")
                if key in ("MemTotal", "MemAvailable"):
                    out["total" if key == "MemTotal" else "available"] = int(val.split()[0]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    return out


def _ram_arg(argv):
    """The -m value of a QEMU command line in bytes (0 when unknown)."""
    for i, a in enumerate(argv):
        if a == "-m" and i + 1 < len(argv):
            v = argv[i + 1].split(",")[0]
            if v.startswith("size="):
                v = v[5:]
            mult = {"K": 1024, "M": MIB, "G": GIB, "T": GIB * 1024}
            try:
                if v and v[-1].upper() in mult:
                    return int(float(v[:-1]) * mult[v[-1].upper()])
                return int(float(v) * MIB)
            except ValueError:
                return 0
    return 0


def running_vms(proc="/proc", exclude_pids=()):
    """Every running QEMU process on the host (ours, libvirt's, a Windows VM...): [{pid, name, ram}]."""
    found = []
    try:
        pids = [p for p in os.listdir(proc) if p.isdigit()]
    except OSError:
        return found
    for pid in pids:
        if int(pid) in exclude_pids:
            continue
        try:
            with open(os.path.join(proc, pid, "cmdline"), "rb") as f:
                argv = [a.decode(errors="replace") for a in f.read().split(b"\0") if a]
        except OSError:
            continue
        if not argv or not os.path.basename(argv[0]).startswith("qemu-system"):
            continue
        name = ""
        for i, a in enumerate(argv):
            if a == "-name" and i + 1 < len(argv):
                name = argv[i + 1].split(",")[0]
                if name.startswith("guest="):
                    name = name[6:]
        found.append({"pid": int(pid), "name": name or "QEMU", "ram": _ram_arg(argv)})
    return found


def memory_check(ram_mib, mem=None, others=None):
    """Can a VM with ram_mib start now? -> (ok, message, details dict).
    Blocks when less than HOST_RESERVE_GIB would stay available for the host."""
    mem = mem or meminfo()
    others = running_vms() if others is None else others
    need = ram_mib * MIB
    left = mem["available"] - need
    d = {"available": mem["available"], "total": mem["total"], "need": need, "left": left, "others": others}
    if mem["total"] and need > mem["total"] - HOST_RESERVE_GIB * GIB:
        return False, _("Za dużo RAM dla VM: komputer ma {total:.1f} GiB, a dla systemu musi zostać {reserve} GiB.").format(
            total=mem["total"] / GIB, reserve=HOST_RESERVE_GIB), d
    if left < HOST_RESERVE_GIB * GIB:
        msg = _("Za mało wolnej pamięci: dostępne {avail:.1f} GiB, VM potrzebuje {need:.1f} GiB, a dla systemu musi "
                "zostać {reserve} GiB.").format(avail=mem["available"] / GIB, need=need / GIB, reserve=HOST_RESERVE_GIB)
        if others:
            msg += " " + _("Działają inne maszyny: {names}.").format(names=", ".join(o["name"] for o in others))
        return False, msg, d
    if others:
        return True, _("Uwaga: działają inne maszyny wirtualne: {names}.").format(names=", ".join(o["name"] for o in others)), d
    return True, _("Po starcie zostanie ok. {left:.1f} GiB wolnej pamięci.").format(left=left / GIB), d


def ovmf_pair():
    """(code, vars) of an OVMF build without Secure Boot, or (None, None)."""
    for code, vars_ in OVMF_CANDIDATES:
        if os.path.exists(code) and os.path.exists(vars_):
            return code, vars_
    return None, None


def image_format(path):
    """'qcow2', 'dmg' (compressed UDIF, "koly" trailer) or 'raw' (also .iso/.dmg files that are plain disk
    images, as made by hdiutil/createinstallmedia)."""
    try:
        with open(path, "rb") as f:
            if f.read(4) == b"QFI\xfb":
                return "qcow2"
            f.seek(0, os.SEEK_END)
            if f.tell() >= 512:
                f.seek(-512, os.SEEK_END)
                if f.read(4) == b"koly":
                    return "dmg"
    except OSError:
        pass
    return "raw"
