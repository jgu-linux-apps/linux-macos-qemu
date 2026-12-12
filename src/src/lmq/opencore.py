"""Automatic OpenCore: download pinned open-source releases (acidanthera, BSD licence), verify their SHA-256,
and build a small EFI boot disk for one VM. Nothing from Apple is downloaded.

Downloads are untrusted data: they are only read with zipfile (no extraction to disk, no path from the
archive is used as a host path) and nothing from them is executed on the host."""
import os
import plistlib
import random
import shutil
import subprocess
import tempfile
import urllib.request
import uuid
import zipfile

from .i18n import _

CACHE_DIR = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"),
                         "linux-macos-qemu", "downloads")
OC_VERSION = "1.0.8"
OC_BUILD = OC_VERSION + "-2"         # bump when the boot disk layout/config changes: VMs rebuild on start
# repo, tag, asset, size, sha256 (pinned: the app accepts these exact files only)
ASSETS = (
    ("OpenCorePkg", "1.0.8", "OpenCore-1.0.8-RELEASE.zip", 10544084,
     "2011e8b7216ecb2645d97ea710df965947edd406846e92050b9bc4190be6d27b"),
    ("Lilu", "1.7.2", "Lilu-1.7.2-RELEASE.zip", 781360,
     "53967d7dcfaab01023a33df2e969a89522f13d6654a6a56ac4711b62dabf3ab8"),
    ("VirtualSMC", "1.3.8", "VirtualSMC-1.3.8-RELEASE.zip", 1400933,
     "2e29a8aaf91b4eb0bcdf5913ed17e70f5cf76531122acd4132eff7813a54de8b"),
    ("WhateverGreen", "1.7.1", "WhateverGreen-1.7.1-RELEASE.zip", 567275,
     "1bfdd2d40290ecce237606db121cbc01d7041179f03394bd59660a2ed52e5c95"),
)
KEXTS = ("Lilu", "VirtualSMC", "WhateverGreen")          # load order: Lilu first
# OpenPartitionDxe reads the Apple Partition Map: createinstallmedia images are APM, which the VM firmware
# (OVMF: GPT/MBR only) cannot see on its own.
DRIVERS = ("OpenRuntime.efi", "OpenPartitionDxe.efi", "OpenHfsPlus.efi", "ResetNvramEntry.efi")
ESP_TYPE = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
IMAGE_MIB = 128
OFFSET = 1024 * 1024                                     # the ESP starts at 1 MiB
MODEL = "iMacPro1,1"


class OpenCoreError(Exception):
    pass


def url(asset):
    repo, tag, name, _size, _sha = asset
    return f"https://github.com/acidanthera/{repo}/releases/download/{tag}/{name}"


def cached_path(asset):
    return os.path.join(CACHE_DIR, asset[2])


def missing(assets=None):
    """Assets not yet in the cache (or with a wrong checksum)."""
    assets = ASSETS if assets is None else assets
    return [a for a in assets if not _verified(cached_path(a), a[4])]


def total_size(assets):
    return sum(a[3] for a in assets)


def _sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


_checked = {}           # (path, size, mtime) -> sha256, so the UI can ask often without re-hashing


def _verified(path, sha):
    try:
        st = os.stat(path)
        key = (path, st.st_size, st.st_mtime_ns)
        if key not in _checked:
            _checked[key] = _sha256(path)
        return _checked[key] == sha
    except OSError:
        return False


def download(assets, progress=None, opener=urllib.request.urlopen):
    """Download into the cache, checking size and SHA-256. progress(done_bytes, total_bytes)."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    total, done = total_size(assets), 0
    for a in assets:
        dest = cached_path(a)
        part = dest + ".part"
        req = urllib.request.Request(url(a), headers={"User-Agent": "linux-macos-qemu"})
        try:
            with opener(req, timeout=30) as r, open(part, "wb") as f:
                got = 0
                while True:
                    chunk = r.read(1 << 16)
                    if not chunk:
                        break
                    got += len(chunk)
                    if got > a[3]:
                        raise OpenCoreError(_("Plik {name} jest większy niż oczekiwano.").format(name=a[2]))
                    f.write(chunk)
                    if progress:
                        progress(done + got, total)
        except OSError as e:
            _rm(part)
            raise OpenCoreError(_("Nie udało się pobrać {name}: {err}").format(name=a[2], err=e)) from e
        except OpenCoreError:
            _rm(part)
            raise
        if not _verified(part, a[4]):
            _rm(part)
            raise OpenCoreError(_("Suma kontrolna {name} się nie zgadza. Plik odrzucono.").format(name=a[2]))
        os.replace(part, dest)
        done += a[3]


def _rm(p):
    try:
        os.remove(p)
    except OSError:
        pass


# ---------------------------------------------------------------- reading the archives (in memory)
def _zip(asset):
    return zipfile.ZipFile(cached_path(asset))


def _find_dir(names, suffix):
    """The archive prefix of a folder ending with suffix (e.g. 'Kexts/VirtualSMC.kext/')."""
    hits = sorted({n[: n.index(suffix) + len(suffix)] for n in names if suffix in n}, key=len)
    if not hits:
        raise OpenCoreError(_("W archiwum brakuje {what}.").format(what=suffix.rstrip("/")))
    return hits[0]


def _safe_rel(name):
    parts = [p for p in name.split("/") if p]
    if any(p in (".", "..") or "\\" in p for p in parts):
        raise OpenCoreError(_("Podejrzana ścieżka w archiwum: {name}").format(name=name))
    return "/".join(parts)


def collect_files(assets=None):
    """{path inside the ESP: bytes} for the boot disk, plus the Sample.plist bytes."""
    assets = ASSETS if assets is None else assets
    oc = _zip(assets[0])
    names = oc.namelist()
    files = {}
    for src, dst in (("X64/EFI/BOOT/BOOTx64.efi", "EFI/BOOT/BOOTx64.efi"),
                     ("X64/EFI/OC/OpenCore.efi", "EFI/OC/OpenCore.efi")):
        if src not in names:
            raise OpenCoreError(_("W archiwum brakuje {what}.").format(what=src))
        files[dst] = oc.read(src)
    drivers = []
    for d in DRIVERS:
        src = "X64/EFI/OC/Drivers/" + d
        if src in names:
            files["EFI/OC/Drivers/" + d] = oc.read(src)
            drivers.append(d)
        elif d != "ResetNvramEntry.efi":
            raise OpenCoreError(_("W archiwum brakuje {what}.").format(what=src))
    if "Docs/Sample.plist" not in names:
        raise OpenCoreError(_("W archiwum brakuje {what}.").format(what="Docs/Sample.plist"))
    sample = oc.read("Docs/Sample.plist")
    kexts = []
    for kname, asset in zip(KEXTS, assets[1:]):
        z = _zip(asset)
        znames = z.namelist()
        prefix = _find_dir(znames, f"{kname}.kext/")
        for n in znames:
            if n.startswith(prefix) and not n.endswith("/"):
                rel = _safe_rel(n[len(prefix):])
                files[f"EFI/OC/Kexts/{kname}.kext/{rel}"] = z.read(n)
        if f"EFI/OC/Kexts/{kname}.kext/Contents/Info.plist" not in files:
            raise OpenCoreError(_("W archiwum brakuje {what}.").format(what=f"{kname}.kext/Contents/Info.plist"))
        kexts.append(kname)
    return files, sample, drivers, kexts


# ---------------------------------------------------------------- config.plist
_SERIAL_CHARS = "0123456789CDFGHJKLMNPQRTVWXY"


def identity(rng=None):
    """A random, plausible-looking SMBIOS identity for one VM (not registered with Apple)."""
    rng = rng or random.SystemRandom()
    pick = lambda n: "".join(rng.choice(_SERIAL_CHARS) for _ in range(n))  # noqa: E731
    serial = "C02" + rng.choice("JKLMN") + pick(1) + pick(3) + "HX87"
    mlb = "C02" + str(rng.randint(7, 9)) + f"{rng.randint(1, 52):02d}" + pick(11)
    return {"serial": serial, "mlb": mlb, "uuid": str(uuid.UUID(int=rng.getrandbits(128), version=4)).upper(),
            "rom": bytes(rng.getrandbits(8) for _ in range(6))}


def make_config(sample_bytes, drivers, kexts, ident, verbose=True):
    """OpenCore's own Sample.plist, changed for a QEMU/KVM virtual machine."""
    c = plistlib.loads(sample_bytes)
    c["ACPI"]["Add"], c["ACPI"]["Delete"], c["ACPI"]["Patch"] = [], [], []
    c["Booter"]["MmioWhitelist"], c["Booter"]["Patch"] = [], []
    c["DeviceProperties"]["Add"], c["DeviceProperties"]["Delete"] = {}, {}
    k = c["Kernel"]
    k["Add"] = [{"Arch": "Any", "BundlePath": f"{n}.kext", "Comment": n, "Enabled": True,
                 "ExecutablePath": f"Contents/MacOS/{n}", "MaxKernel": "", "MinKernel": "",
                 "PlistPath": "Contents/Info.plist"} for n in kexts]
    k["Block"], k["Force"], k["Patch"] = [], [], []
    for q in ("DisableIoMapper", "PanicNoKextDump", "PowerTimeoutKernelPanic", "ProvideCurrentCpuInfo"):
        k["Quirks"][q] = True
    m = c["Misc"]
    m["Boot"].update({"Timeout": 5, "PickerMode": "Builtin", "HideAuxiliary": False, "ShowPicker": True})
    m["Security"].update({"SecureBootModel": "Disabled", "Vault": "Optional", "ScanPolicy": 0,
                          "AllowSetDefault": True})
    m["Entries"], m["Tools"] = [], []
    nv = c["NVRAM"]["Add"]["7C436110-AB2A-4BBB-A880-FE41995C9F82"]
    nv["boot-args"] = "-v keepsyms=1" if verbose else "keepsyms=1"
    nv["prev-lang:kbd"] = b"en-US:0"
    nv["csr-active-config"] = b"\x00\x00\x00\x00"
    g = c["PlatformInfo"]["Generic"]
    g.update({"SystemProductName": MODEL, "SystemSerialNumber": ident["serial"], "MLB": ident["mlb"],
              "SystemUUID": ident["uuid"], "ROM": ident["rom"], "SpoofVendor": True})
    c["PlatformInfo"]["UpdateSMBIOSMode"] = "Create"
    c["UEFI"]["Drivers"] = [{"Arguments": "", "Comment": d, "Enabled": True, "LoadEarly": False, "Path": d}
                            for d in drivers]
    c["UEFI"]["APFS"].update({"MinDate": -1, "MinVersion": -1})
    c["UEFI"]["Output"]["Resolution"] = "Max"
    return plistlib.dumps(c, fmt=plistlib.FMT_XML)


# ---------------------------------------------------------------- the boot disk
def tools_missing():
    return [t for t in ("sfdisk", "mkfs.fat", "mmd", "mcopy") if not _which(t)]


def _which(t):
    return shutil.which(t) or next((p for p in (f"/usr/sbin/{t}", f"/sbin/{t}") if os.path.exists(p)), None)


def _run(argv, **kw):
    env = dict(os.environ, MTOOLS_SKIP_CHECK="1")
    r = subprocess.run(argv, capture_output=True, text=True, env=env, **kw)
    if r.returncode != 0:
        raise OpenCoreError(f"{os.path.basename(argv[0])}: {(r.stderr or r.stdout).strip()}")
    return r


def build_image(dest, files, config):
    """A raw GPT disk with one FAT32 EFI partition holding EFI/BOOT and EFI/OC. Needs no root."""
    lack = tools_missing()
    if lack:
        raise OpenCoreError(_("Brakuje narzędzi: {tools} (pakiety mtools, dosfstools, fdisk).").format(
            tools=", ".join(lack)))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmpdir = tempfile.mkdtemp(prefix="lmq-oc-")
    try:
        img = os.path.join(tmpdir, "OpenCore.img")
        with open(img, "wb") as f:
            f.truncate(IMAGE_MIB * 1024 * 1024)
        _run([_which("sfdisk"), "--quiet", img],
             input=f"label: gpt\nstart=2048, type={ESP_TYPE}, name=\"EFI\"\n")
        sectors = (IMAGE_MIB * 1024 * 1024 - OFFSET) // 512 - 34
        _run([_which("mkfs.fat"), "-F", "32", "-n", "OPENCORE", "--offset", "2048", img, str(sectors // 2)])
        tree = os.path.join(tmpdir, "esp")
        allfiles = dict(files)
        allfiles["EFI/OC/config.plist"] = config
        for rel, data in allfiles.items():
            p = os.path.join(tree, *_safe_rel(rel).split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(data)
        target = f"{img}@@{OFFSET}"
        _run([_which("mcopy"), "-s", "-i", target, os.path.join(tree, "EFI"), "::"])
        shutil.move(img, dest + ".new")
        os.replace(dest + ".new", dest)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    return dest


def list_image(path):
    """Files on the boot disk (for checks): mdir output."""
    return _run([_which("mdir"), "-/", "-b", "-i", f"{path}@@{OFFSET}", "::"]).stdout


def ident_to_json(ident):
    return {**ident, "rom": ident["rom"].hex()}


def ident_from_json(d):
    try:
        return {"serial": d["serial"], "mlb": d["mlb"], "uuid": d["uuid"], "rom": bytes.fromhex(d["rom"])}
    except (KeyError, TypeError, ValueError):
        return None


def build_for_vm(vm):
    """Build the VM's OpenCore.img from the cached downloads. The SMBIOS identity is made once per VM and
    kept in vm.json, so macOS sees the same "Mac" after a rebuild."""
    if missing():
        raise OpenCoreError(_("Najpierw trzeba pobrać OpenCore."))
    files, sample, drivers, kexts = collect_files()
    ident = ident_from_json(vm.smbios) or identity()
    build_image(vm.auto_opencore_path, files, make_config(sample, drivers, kexts, ident, verbose=vm.verbose_boot))
    vm.smbios = ident_to_json(ident)
    vm.opencore_version = OC_BUILD
    vm.save()
    return ident
