"""OpenCore download/build tests with synthetic archives (nothing is fetched from the network)."""
import hashlib
import io
import os
import plistlib
import random
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
os.environ["LMQ_LANG"] = "pl"
_TMP = tempfile.mkdtemp(prefix="lmq-octest-")
os.environ.setdefault("XDG_DATA_HOME", os.path.join(_TMP, "data"))
os.environ.setdefault("XDG_RUNTIME_DIR", os.path.join(_TMP, "run"))

from lmq import host, opencore as oc, vm as vmmod  # noqa: E402

SAMPLE = {
    "ACPI": {"Add": [{"Path": "SSDT-1.aml"}], "Delete": [], "Patch": [{}], "Quirks": {}},
    "Booter": {"MmioWhitelist": [{}], "Patch": [], "Quirks": {"AvoidRuntimeDefrag": True}},
    "DeviceProperties": {"Add": {"PciRoot(0x0)": {}}, "Delete": {}},
    "Kernel": {"Add": [{"BundlePath": "Other.kext"}], "Block": [], "Force": [], "Patch": [{}],
               "Quirks": {"DisableIoMapper": False}, "Emulate": {}},
    "Misc": {"Boot": {"Timeout": 0}, "Security": {"SecureBootModel": "Default", "Vault": "Secure"},
             "Entries": [{}], "Tools": [{}], "Debug": {}},
    "NVRAM": {"Add": {"7C436110-AB2A-4BBB-A880-FE41995C9F82": {"boot-args": "", "prev-lang:kbd": b"ru-RU:252"}}},
    "PlatformInfo": {"Generic": {"SystemProductName": "iMac19,1"}, "UpdateSMBIOSMode": "TryOverwrite"},
    "UEFI": {"Drivers": [{"Path": "HfsPlus.efi"}], "APFS": {"MinDate": 0, "MinVersion": 0},
             "Output": {"Resolution": ""}, "Quirks": {}},
}


def _zip(entries):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, data in entries.items():
            z.writestr(n, data)
    return b.getvalue()


def _kext(prefix, name):
    return {f"{prefix}{name}.kext/Contents/Info.plist": b"<plist/>",
            f"{prefix}{name}.kext/Contents/MacOS/{name}": b"\xcf\xfa\xed\xfe" + name.encode()}


ARCHIVES = {
    "OpenCore-T.zip": _zip({"X64/EFI/BOOT/BOOTx64.efi": b"MZboot", "X64/EFI/OC/OpenCore.efi": b"MZoc",
                            "X64/EFI/OC/Drivers/OpenRuntime.efi": b"MZrt",
                            "X64/EFI/OC/Drivers/OpenPartitionDxe.efi": b"MZpart",
                            "X64/EFI/OC/Drivers/OpenHfsPlus.efi": b"MZhfs",
                            "X64/EFI/OC/Drivers/ResetNvramEntry.efi": b"MZnv",
                            "Docs/Sample.plist": plistlib.dumps(SAMPLE)}),
    "Lilu-T.zip": _zip({**_kext("", "Lilu"), "Lilu.kext.dSYM/x": b"dbg"}),
    "VirtualSMC-T.zip": _zip({**_kext("Kexts/", "VirtualSMC"), **_kext("Kexts/", "SMCProcessor")}),
    "WhateverGreen-T.zip": _zip(_kext("", "WhateverGreen")),
}
FAKE = tuple((n.split("-")[0], "t", n, len(d), hashlib.sha256(d).hexdigest()) for n, d in ARCHIVES.items())


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def opener_for(data_by_name):
    def opener(req, timeout=0):
        return _Resp(data_by_name[req.full_url.rsplit("/", 1)[1]])
    return opener


class Download(unittest.TestCase):
    def setUp(self):
        oc.CACHE_DIR = tempfile.mkdtemp(dir=_TMP)

    def test_download_verifies_and_caches(self):
        seen = []
        oc.download(FAKE, progress=lambda d, t: seen.append((d, t)), opener=opener_for(ARCHIVES))
        self.assertEqual(oc.missing(FAKE), [])
        self.assertEqual(seen[-1][0], seen[-1][1])

    def test_bad_checksum_rejected(self):
        bad = dict(ARCHIVES, **{"Lilu-T.zip": b"x" * len(ARCHIVES["Lilu-T.zip"])})
        with self.assertRaises(oc.OpenCoreError):
            oc.download(FAKE, opener=opener_for(bad))
        self.assertFalse(os.path.exists(oc.cached_path(FAKE[1])))
        self.assertFalse(any(n.endswith(".part") for n in os.listdir(oc.CACHE_DIR)))

    def test_oversize_rejected(self):
        big = dict(ARCHIVES, **{"OpenCore-T.zip": ARCHIVES["OpenCore-T.zip"] + b"extra"})
        with self.assertRaises(oc.OpenCoreError):
            oc.download(FAKE[:1], opener=opener_for(big))

    def test_pinned_assets_look_right(self):
        for repo, tag, name, size, sha in oc.ASSETS:
            self.assertTrue(name.endswith("-RELEASE.zip"))
            self.assertEqual(len(sha), 64)
            self.assertTrue(oc.url((repo, tag, name, size, sha)).startswith("https://github.com/acidanthera/"))


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        oc.CACHE_DIR = tempfile.mkdtemp(dir=_TMP)
        oc.download(FAKE, opener=opener_for(ARCHIVES))

    def test_collect_files(self):
        files, sample, drivers, kexts = oc.collect_files(FAKE)
        self.assertIn("EFI/BOOT/BOOTx64.efi", files)
        self.assertIn("EFI/OC/Kexts/VirtualSMC.kext/Contents/MacOS/VirtualSMC", files)
        self.assertNotIn("EFI/OC/Kexts/SMCProcessor.kext/Contents/Info.plist", files)
        self.assertFalse(any("dSYM" in f for f in files))
        self.assertEqual(kexts, ["Lilu", "VirtualSMC", "WhateverGreen"])
        self.assertEqual(drivers, ["OpenRuntime.efi", "OpenPartitionDxe.efi", "OpenHfsPlus.efi",
                                   "ResetNvramEntry.efi"])

    def test_path_traversal_rejected(self):
        evil = _zip({**_kext("", "Lilu"), "Lilu.kext/../../evil": b"x"})
        with open(oc.cached_path(FAKE[1]), "wb") as f:
            f.write(evil)
        try:
            with self.assertRaises(oc.OpenCoreError):
                oc.collect_files(FAKE)
        finally:
            with open(oc.cached_path(FAKE[1]), "wb") as f:
                f.write(ARCHIVES["Lilu-T.zip"])

    def test_config(self):
        ident = oc.identity(random.Random(1))
        c = plistlib.loads(oc.make_config(plistlib.dumps(SAMPLE), ["OpenRuntime.efi", "OpenHfsPlus.efi"],
                                          ["Lilu", "VirtualSMC"], ident))
        self.assertEqual(c["ACPI"]["Add"], [])
        self.assertEqual([k["BundlePath"] for k in c["Kernel"]["Add"]], ["Lilu.kext", "VirtualSMC.kext"])
        self.assertEqual(c["Misc"]["Security"]["SecureBootModel"], "Disabled")
        self.assertEqual(c["PlatformInfo"]["Generic"]["SystemProductName"], "iMacPro1,1")
        self.assertEqual(c["PlatformInfo"]["Generic"]["ROM"], ident["rom"])
        self.assertEqual([d["Path"] for d in c["UEFI"]["Drivers"]], ["OpenRuntime.efi", "OpenHfsPlus.efi"])
        self.assertEqual(c["NVRAM"]["Add"]["7C436110-AB2A-4BBB-A880-FE41995C9F82"]["prev-lang:kbd"], b"en-US:0")
        self.assertTrue(c["Kernel"]["Quirks"]["ProvideCurrentCpuInfo"])

    def test_identity_shape(self):
        i = oc.identity(random.Random(2))
        self.assertEqual(len(i["serial"]), 12)
        self.assertEqual(len(i["mlb"]), 17)
        self.assertEqual(len(i["rom"]), 6)
        self.assertEqual(oc.ident_from_json(oc.ident_to_json(i)), i)

    @unittest.skipIf(oc.tools_missing(), "mtools/dosfstools/sfdisk missing")
    def test_build_for_vm_makes_bootable_layout_and_keeps_identity(self):
        orig = oc.ASSETS
        oc.ASSETS = FAKE
        try:
            v = vmmod.VM(id="octest", name="OC test")
            os.makedirs(v.dir, exist_ok=True)
            first = oc.build_for_vm(v)
            listing = oc.list_image(v.auto_opencore_path)
            for f in ("::/EFI/BOOT/BOOTx64.efi", "::/EFI/OC/OpenCore.efi", "::/EFI/OC/config.plist",
                      "::/EFI/OC/Drivers/OpenHfsPlus.efi", "::/EFI/OC/Kexts/Lilu.kext/Contents/Info.plist"):
                self.assertIn(f, listing)
            self.assertEqual(host.image_format(v.auto_opencore_path), "raw")
            with open(v.auto_opencore_path, "rb") as f:
                f.seek(512)
                self.assertEqual(f.read(8), b"EFI PART")            # GPT header
            second = oc.build_for_vm(vmmod.VM.from_dict({**v.__dict__}))
            self.assertEqual(first["serial"], second["serial"])  # same "Mac" after a rebuild
            self.assertEqual(v.opencore_version, oc.OC_BUILD)
            self.assertIn("::/EFI/OC/Drivers/OpenPartitionDxe.efi", listing)
        finally:
            oc.ASSETS = orig


class Formats(unittest.TestCase):
    def test_dmg_detection_and_installer_flags(self):
        d = os.path.join(_TMP, "udif.dmg")
        with open(d, "wb") as f:
            f.write(b"\0" * 4096 + b"koly" + b"\0" * 508)
        raw = os.path.join(_TMP, "plain.dmg")
        with open(raw, "wb") as f:
            f.write(b"ER\x02\x00" + b"\0" * 4092)
        self.assertEqual(host.image_format(d), "dmg")
        self.assertEqual(host.image_format(raw), "raw")
        argv = vmmod.VM(id="f", name="F", installer=d).command("q", ovmf_code="/c")
        self.assertTrue(any(a.startswith("id=InstallMedia,if=none,readonly=on,format=dmg") for a in argv))
        argv = vmmod.VM(id="f", name="F", installer=raw).command("q", ovmf_code="/c")
        self.assertTrue(any(a.startswith("id=InstallMedia,if=none,snapshot=on,format=raw") for a in argv))
        self.assertTrue(any("file=" + vmmod.VM(id="f", name="F").auto_opencore_path in a for a in argv))


if __name__ == "__main__":
    unittest.main()
