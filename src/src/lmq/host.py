"""Read-only facts about the host: CPU, memory and other running QEMU virtual machines."""
import os

from .i18n import _

GIB = 1024 ** 3
MIB = 1024 ** 2
HOST_RESERVE_GIB = 4          # RAM that must stay free for the host after the VM gets its share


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
