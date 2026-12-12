"""reims-ctl front end: parsing its output and building its command lines (no VM is started)."""
import os
import stat
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
os.environ["LMQ_LANG"] = "pl"

from lmq import reims  # noqa: E402

DOCTOR = """ok   host: Linux on x86-64, runs q35-x86_64 and vmapple-arm64 VMs
ok   cpu: AMD Ryzen 5 7235HS, with AVX2
FAIL /dev/udmabuf: missing
     sudo modprobe udmabuf
ok   vm.max_map_count: 1048576: sudo sysctl -w vm.max_map_count=4194304, and a file in /etc/sysctl.d
"""

GPUS = """By default a VM gets the only GPU, or, of several, a discrete GPU before an integrated one.
 1. NVIDIA GeForce RTX 4050 Laptop GPU  [10de:28e1]  /usr/share/vulkan/icd.d/nvidia_icd.json
 2. llvmpipe (LLVM 22.1.8, 256 bits)  [10005:0000]  /usr/share/vulkan/icd.d/lvp_icd.json
Give a VM one with: reims-ctl set NAME --gpu NUMBER
"""

SNAPS = """name               taken                space
before the update  2026-12-10 18:22:01  2.1 GB
fresh              2026-12-11 09:00:00  120 MB
not in snapshots: ~/disks/data.img (used in place)
"""

TOML = b"""name = "Tahoe"
profile = "q35-x86_64"
cpus = 4
memory_mib = 8192
disk = "disk.qcow2"
stop_timeout_secs = 90
graphics = "reims-vgpu"

[display]
resolution = "1920x1080"
borderless = false
refresh_rate = 60.0

[gpu]
name = "NVIDIA GeForce RTX 4050 Laptop GPU"

[audio]
enabled = true

[network]
enabled = true

[q35]
installer = "installer.img"
cpu_model = "Skylake-Client-noTSX-IBRS"
"""


class Parsing(unittest.TestCase):
    def test_list_json(self):
        vms = reims.list_vms('[{"dir": "/x/Tahoe", "name": "Tahoe", "pid": null, "state": "stopped"}, {"x": 1}]')
        self.assertEqual([v["name"] for v in vms], ["Tahoe"])
        self.assertEqual(reims.list_vms("not json"), [])

    def test_doctor(self):
        checks = reims.parse_doctor(DOCTOR)
        self.assertEqual(len(checks), 4)
        self.assertTrue(checks[0][0])
        self.assertEqual(checks[2][:2], (False, "/dev/udmabuf"))
        self.assertIn("sudo modprobe udmabuf", checks[2][2])   # the indented line joins its check
        self.assertEqual(checks[3][1], "vm.max_map_count")

    def test_gpus(self):
        self.assertEqual(reims.parse_gpus(GPUS), [(1, "NVIDIA GeForce RTX 4050 Laptop GPU", "10de:28e1"),
                                                  (2, "llvmpipe (LLVM 22.1.8, 256 bits)", "10005:0000")])

    def test_snapshots(self):
        s = reims.parse_snapshots(SNAPS)
        self.assertEqual([x["name"] for x in s], ["before the update", "fresh"])
        self.assertEqual(s[0]["taken"], "2026-12-10 18:22:01")
        self.assertEqual(s[1]["space"], "120 MB")
        self.assertEqual(reims.parse_snapshots("Tahoe has no snapshots: reims-ctl snapshot take Tahoe takes one"), [])

    def test_summary(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "vm.toml"), "wb") as f:
                f.write(TOML)
            c = reims.summary(reims.load_config(d), d)
        self.assertEqual((c["cpus"], c["memory_mib"], c["refresh_rate"]), (4, 8192, "60"))
        self.assertEqual(c["installer"], os.path.join(d, "installer.img"))
        self.assertEqual(c["gpu"], "NVIDIA GeForce RTX 4050 Laptop GPU")
        self.assertEqual(reims.summary({})["refresh_rate"], "auto")
        self.assertEqual(reims.load_config("/nonexistent"), {})

    def test_percent_and_memory(self):
        self.assertAlmostEqual(reims.percent("downloading  42.5% of 961 MB"), 0.425)
        self.assertIsNone(reims.percent("making the disk"))
        self.assertEqual(reims.parse_memory("8G"), 8192)
        self.assertEqual(reims.parse_memory("512M"), 512)
        self.assertEqual(reims.parse_memory("x"), 0)

    def test_short_gpu(self):
        self.assertEqual(reims.short_gpu("NVIDIA GeForce RTX 4050 Laptop GPU"), "RTX 4050 Laptop GPU")
        self.assertEqual(reims.short_gpu("llvmpipe (LLVM 22.1.8, 256 bits)"), "llvmpipe (LLVM 22.1.8, 256 bits)")

    def test_names(self):
        self.assertTrue(reims.valid_name("Tahoe"))
        self.assertTrue(reims.valid_name("mac os-2.test"))
        self.assertFalse(reims.valid_name("../x"))
        self.assertFalse(reims.valid_name("-x"))
        self.assertFalse(reims.valid_name("Tahoe", taken=["Tahoe"]))


class Commands(unittest.TestCase):
    def test_create_from_apple(self):
        a = reims.create_args("Tahoe", macos="tahoe", cpus=4, memory_gib=8, disk_gb=128, gpu=1,
                              resolution="1920x1080", refresh="60", start=True)
        self.assertEqual(a, ["create", "Tahoe", "--cpus", "4", "--memory", "8G", "--graphics", "reims-vgpu",
                             "--disk-size", "128G", "--macos", "tahoe", "--gpu", "1",
                             "--resolution", "1920x1080", "--refresh-rate", "60", "--start"])

    def test_create_own_image_and_disk(self):
        a = reims.create_args("m", installer="/i/Sonoma.dmg", graphics="vmware-svga", network=False, audio=False)
        self.assertIn("--installer", a)
        self.assertNotIn("--resolution", a)          # vmware-svga has QEMU's own window
        self.assertEqual(a[a.index("--network") + 1], "false")
        self.assertEqual(a[a.index("--audio") + 1], "false")
        b = reims.create_args("m", disk="/d/mac.qcow2", macos="", installer="")
        self.assertIn("--disk", b)
        self.assertNotIn("--disk-size", b)
        c = reims.create_args("m", macos="sonoma", offline=True)
        self.assertIn("--offline", c)

    def test_set_args(self):
        old = reims.summary({"cpus": 4, "memory_mib": 8192, "display": {"resolution": "1920x1080",
                                                                          "refresh_rate": 60.0}})
        self.assertEqual(reims.set_args("T", old, dict(old)), [])
        new = dict(old, cpus=6, memory_mib=12288, refresh_rate="auto", audio=False, gpu_pick=2)
        self.assertEqual(reims.set_args("T", old, new),
                         ["set", "T", "--cpus", "6", "--memory", "12G", "--refresh-rate", "auto",
                          "--audio", "false", "--gpu", "2"])
        self.assertIn("6656M", reims.set_args("T", old, dict(old, memory_mib=6656)))

    def test_shortcut(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ["XDG_DATA_HOME"] = d
            try:
                path = reims.write_shortcut("My Mac", "/home/u/.cargo/bin/reims-ctl", "io.github.jgu.LinuxMacosQemu")
                self.assertTrue(path.endswith("linux-macos-qemu-vm-My-Mac.desktop"))
                text = open(path, encoding="utf-8").read()
                self.assertIn('Exec="/home/u/.cargo/bin/reims-ctl" start "My Mac"', text)
                self.assertTrue(os.stat(path).st_mode & stat.S_IXUSR)
                self.assertTrue(reims.remove_shortcut("My Mac"))
                self.assertFalse(reims.remove_shortcut("My Mac"))
            finally:
                del os.environ["XDG_DATA_HOME"]

    def test_run_and_stream_with_fake_ctl(self):
        with tempfile.TemporaryDirectory() as d:
            fake = os.path.join(d, "reims-ctl")
            with open(fake, "w") as f:
                f.write('#!/bin/sh\n[ -z "$CHROME_DESKTOP" ] || exit 9\n'
                        'printf "a 10%%\\rb 50%%\\rc 100%%\\n" ; echo "args: $*"; exit 3\n')
            os.chmod(fake, 0o755)
            os.environ["CHROME_DESKTOP"] = "x.desktop"
            try:
                lines = []
                rc = reims.stream(["create", "x y"], lines.append, ctl=fake)
                self.assertEqual(rc, 3)
                self.assertEqual(lines, ["a 10%", "b 50%", "c 100%", "args: create x y"])
                rc, out = reims.run(["list"], ctl=fake)
                self.assertEqual(rc, 3)
                self.assertIn("args: list", out)
            finally:
                del os.environ["CHROME_DESKTOP"]
        self.assertEqual(reims.run(["list"], ctl="/nonexistent/reims-ctl")[0], 126)


if __name__ == "__main__":
    unittest.main()
