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


USB_OUT = """ 1. Azurewave Integrated Camera  [13d3:54b6]  camera
 2. Realtek Bluetooth Radio  [0bda:4853]  Bluetooth
 3. UGREEN Mouse  [2b89:6206]  keyboard, mouse
 4. YubiKey OTP+FIDO+CCID  [1050:0407]
Give a VM one with: reims-ctl usb NAME --add NUMBER
"""

DISKS_OUT = """ 1. WDC PC SN720, 512.1 GB  /dev/disk/by-id/nvme-WDC_1850  (nvme0n1p1 mounted at /mnt/d, you can't open it)
 2. Samsung T7, 1.0 TB  /dev/disk/by-id/usb-Samsung_T7_123  (you can't open it)
 3. Kingston, 64.0 GB  /dev/disk/by-id/usb-Kingston_99
Give a VM one with: reims-ctl disks NAME --add NUMBER
"""


class Devices(unittest.TestCase):
    def test_parse_usb(self):
        devs = reims.parse_usb(USB_OUT)
        self.assertEqual([d["id"] for d in devs], ["13d3:54b6", "0bda:4853", "2b89:6206", "1050:0407"])
        self.assertEqual(devs[3]["name"], "YubiKey OTP+FIDO+CCID")
        self.assertEqual(devs[3]["notes"], "")
        self.assertTrue(reims.usb_is_input(devs[2]))
        self.assertFalse(reims.usb_is_input(devs[0]))

    def test_parse_disks(self):
        d = reims.parse_disks(DISKS_OUT)
        self.assertEqual(len(d), 3)
        self.assertFalse(d[0]["usable"])                 # mounted: never
        self.assertTrue(d[1]["usable"])                  # only needs a udev rule, which reims-ctl explains
        self.assertTrue(d[2]["usable"])
        self.assertEqual(d[2]["path"], "/dev/disk/by-id/usb-Kingston_99")
        self.assertEqual(d[0]["name"], "WDC PC SN720, 512.1 GB")


    def test_give_args(self):
        self.assertEqual(reims.give_args("m", [], []), [])
        self.assertEqual(reims.give_args("m", ["1050:0407", "2b89:6206"], ["/dev/disk/by-id/x"]),
                         [["usb", "m", "--add", "1050:0407", "--add", "2b89:6206"],
                          ["disks", "m", "--add", "/dev/disk/by-id/x"]])


class Forwards(unittest.TestCase):
    def test_spec_from_toml(self):
        self.assertEqual(reims.forward_spec({"host_port": 2222, "guest_port": 22}), "tcp:127.0.0.1:2222-:22")
        self.assertEqual(reims.forward_spec({"protocol": "udp", "bind": "all", "host_port": 5353, "guest_port": 53}),
                         "udp:0.0.0.0:5353-:53")

    def test_parse_and_make(self):
        f = reims.parse_forward("tcp:0.0.0.0:1445-:445")
        self.assertEqual(f, {"protocol": "tcp", "everywhere": True, "host_port": 1445, "guest_port": 445})
        self.assertIsNone(reims.parse_forward("tcp:0.0.0.0:0-:445"))
        self.assertIsNone(reims.parse_forward("nonsense"))
        self.assertEqual(reims.make_forward("tcp", 8080, 80), "tcp:127.0.0.1:8080-:80")

    def test_forward_args(self):
        self.assertEqual(reims.forward_args("m", []), ["set", "m", "--forward", "none"])
        self.assertEqual(reims.forward_args("m", ["a", "b"]), ["set", "m", "--forward", "a", "--forward", "b"])

    def test_summary_reads_new_tables(self):
        cfg = {"network": {"ssh_port": 2222, "forwards": [{"host_port": 8080, "guest_port": 80}]},
               "usb": [{"id": "1050:0407", "name": "YubiKey"}], "host_disk": [{"path": "/dev/disk/by-id/x"}],
               "display": {"count": 2}}
        s = reims.summary(cfg)
        self.assertEqual(s["ssh_port"], 2222)
        self.assertEqual(s["forwards"], ["tcp:127.0.0.1:8080-:80"])
        self.assertEqual(s["usb"][0]["id"], "1050:0407")
        self.assertEqual(s["host_disks"][0]["path"], "/dev/disk/by-id/x")
        self.assertEqual(s["displays"], 2)

    def test_set_args_displays_ssh(self):
        old = reims.summary({})
        new = dict(old, displays=3, ssh_port=2222)
        a = reims.set_args("m", old, new)
        self.assertIn("--displays", a)
        self.assertEqual(a[a.index("--displays") + 1], "3")
        self.assertEqual(a[a.index("--ssh-port") + 1], "2222")

    def test_start_stage(self):
        self.assertEqual(reims.start_stage("waiting for its window to show"), "Czekam na okno maszyny")
        self.assertIsNone(reims.start_stage("hello"))
        from lmq.i18n_en import EN
        for _w, label in reims.START_STAGES:
            self.assertIn(label, EN)


class Commands(unittest.TestCase):
    def test_create_from_apple(self):
        a = reims.create_args("Tahoe", macos="tahoe", cpus=4, memory_gib=8, disk_gb=128, gpu=1,
                              resolution="1920x1080", refresh="60")
        self.assertEqual(a, ["create", "Tahoe", "--cpus", "4", "--memory", "8G", "--graphics", "reims-vgpu",
                             "--disk-size", "128G", "--macos", "tahoe", "--gpu", "1",
                             "--resolution", "1920x1080", "--refresh-rate", "60"])
        self.assertNotIn("--start", a)                # a new VM never starts by itself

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


class Share(unittest.TestCase):
    OWN = ["-boot", "menu=on", "-virtfs", "local,id=mine,path=/x,mount_tag=x,security_model=none"]

    def extra(self, args):
        import shlex
        self.assertEqual(args[:2], ["set", "mac"])
        return shlex.split(args[2].removeprefix("--extra-args="))

    def test_add_change_remove_keeps_own_args(self):
        share = {"path": "/home/u/a b,readonly=off", "readonly": True}
        extra = self.extra(reims.share_args("mac", self.OWN, share))
        self.assertEqual(extra[:4], self.OWN)
        self.assertEqual(reims.find_share(extra), share)
        extra = self.extra(reims.share_args("mac", extra, {"path": "/home/u/c", "readonly": False}))
        self.assertEqual(reims.find_share(extra), {"path": "/home/u/c", "readonly": False})
        self.assertEqual(len(extra), 6)
        self.assertEqual(self.extra(reims.share_args("mac", extra, None)), self.OWN)
        self.assertIsNone(reims.find_share(self.OWN))

    def test_problem(self):
        with tempfile.TemporaryDirectory() as home:
            for d in ("shared", ".ssh"):
                os.mkdir(os.path.join(home, d))
            os.symlink(home, os.path.join(home, "shared", "link"))
            def p(*a):
                return reims.share_problem(os.path.join(home, *a), home=home)
            self.assertEqual(p("shared"), "")
            self.assertEqual(p("gone"), "missing")
            self.assertEqual(p(".ssh"), "broad")
            self.assertEqual(p(), "broad")
            self.assertEqual(p("shared", "link"), "broad")
            self.assertEqual(reims.share_problem("/", home=home), "broad")
            self.assertEqual(reims.share_problem("/etc", home=home), "system")

    def test_prepare(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            os.mkdir(os.path.join(d, "sub"))
            script = os.path.join(d, reims.SHARE_SETUP)
            self.assertEqual(reims.share_prepare(d, True), "")
            self.assertEqual(subprocess.run(["sh", "-n", script]).returncode, 0)
            with open(script, "w") as f:
                f.write("mine")
            self.assertIn(reims.SHARE_SETUP, reims.share_prepare(d, True))
            with open(script) as f:
                self.assertEqual(f.read(), "mine")

    def run_setup(self, edit_ok, noowners_ok):
        """Runs the setup script with fake macOS commands -> (log, plist, leftovers)."""
        import plistlib
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            vol, bin_, etc = (os.path.join(d, x) for x in ("vol", "bin", "etc"))
            for x in (vol, bin_, etc):
                os.mkdir(x)
            fakes = {
                "uname": "echo Darwin", "id": 'if [ "$1" = -u ]; then echo 0; else echo "uid=501"; fi',
                "sw_vers": "echo 26.7.4", "launchctl": "exit 0", "chown": "exit 0", "open": "exit 0",
                "mount_9p": f"touch {d}/mounted",
                "mount": f'if [ $# = 0 ]; then [ -e {d}/mounted ] && echo "9pfs on {vol} (x)"; exit 0; fi; '
                         + (f"touch {d}/noowners" if noowners_ok else "exit 1"),
                "sudo": 'shift 2; case "$3" in *Desktop*) exit 0;; *">>"*) '
                        + ("" if edit_ok else f'[ -e {d}/noowners ] || exit 1;') + ' ;; esac; exec "$@"',
            }
            for name, body in fakes.items():
                path = os.path.join(bin_, name)
                with open(path, "w") as f:
                    f.write("#!/bin/sh\n" + body + "\n")
                os.chmod(path, 0o755)
            s = reims.SHARE_SCRIPT.replace("VOL=/Volumes/$TAG", f"VOL={vol}").replace("/Library/LaunchDaemons", etc)
            r = subprocess.run(["sh", "-c", s], capture_output=True, text=True,
                               env={"PATH": bin_ + ":/usr/bin:/bin", "SUDO_USER": "me"})
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(os.path.join(etc, "io.github.jgu.lmq-shared.plist"), "rb") as f:
                plist = plistlib.load(f)
            with open(os.path.join(vol, "macos-setup.log")) as f:
                return f.read(), plist["ProgramArguments"][2], sorted(os.listdir(vol))

    def test_setup_script(self):
        log, cmd, files = self.run_setup(edit_ok=False, noowners_ok=True)
        self.assertIn("with noowners: OK", log)
        self.assertIn("mount -u -o noowners", cmd)
        self.assertEqual(files, ["macos-setup.log"])
        log, cmd, _f = self.run_setup(edit_ok=True, noowners_ok=False)
        self.assertIn("change it in place: OK", log)
        self.assertNotIn("noowners", cmd)
        log, cmd, _f = self.run_setup(edit_ok=False, noowners_ok=False)
        self.assertIn("with noowners: FAILED", log)
        self.assertNotIn("noowners", cmd)

    def test_refresh_script(self):
        with tempfile.TemporaryDirectory() as d:
            script = os.path.join(d, reims.SHARE_SETUP)
            self.assertEqual(reims.write_share_script(d, only_refresh=True), "")
            self.assertFalse(os.path.exists(script))
            with open(script, "w") as f:
                f.write("#!/bin/sh\n" + reims.SHARE_MARK + "\nold")
            reims.write_share_script(d, only_refresh=True)
            with open(script) as f:
                self.assertEqual(f.read(), reims.SHARE_SCRIPT)


if __name__ == "__main__":
    unittest.main()
