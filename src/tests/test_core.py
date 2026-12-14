"""Host and translation tests (no GTK, no VM): python3 -m unittest discover -s tests"""
import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
os.environ["LMQ_LANG"] = "pl"
_TMP = tempfile.mkdtemp(prefix="lmq-test-")
os.environ["XDG_DATA_HOME"] = os.path.join(_TMP, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(_TMP, "config")
os.environ["XDG_RUNTIME_DIR"] = os.path.join(_TMP, "run")

from lmq import host  # noqa: E402
from lmq.i18n_en import EN  # noqa: E402

GIB = host.GIB


class Memory(unittest.TestCase):
    def test_blocks_when_host_would_starve(self):
        ok, msg, _d = host.memory_check(4096, mem={"total": 14 * GIB, "available": 7 * GIB}, others=[])
        self.assertFalse(ok)

    def test_allows_with_headroom(self):
        ok, _m, d = host.memory_check(4096, mem={"total": 14 * GIB, "available": 11 * GIB}, others=[])
        self.assertTrue(ok)
        self.assertEqual(d["left"], 5 * GIB)          # 11 - 4 for the guest - 2 for QEMU itself

    def test_counts_qemu_overhead(self):
        # 8 GiB for the guest with 13 available left 5 GiB before; with QEMU's own share it is 3 < 4: blocked
        ok, msg, _d = host.memory_check(8 * 1024, mem={"total": 15 * GIB, "available": 13 * GIB}, others=[])
        self.assertFalse(ok)
        self.assertIn("swap", msg)

    def test_max_vm_ram(self):
        self.assertEqual(host.max_vm_ram_gib(15 * GIB), 9)
        self.assertEqual(host.max_vm_ram_gib(8 * GIB), 4)

    def test_too_big_for_machine(self):
        ok, _m, _d = host.memory_check(12 * 1024, mem={"total": 14 * GIB, "available": 13 * GIB}, others=[])
        self.assertFalse(ok)

    def test_warns_about_other_vms(self):
        ok, msg, _d = host.memory_check(2048, mem={"total": 32 * GIB, "available": 20 * GIB},
                                        others=[{"pid": 1, "name": "win11", "ram": 8 * GIB}])
        self.assertTrue(ok)
        self.assertIn("win11", msg)

    def test_ram_arg(self):
        self.assertEqual(host._ram_arg(["q", "-m", "4096"]), 4096 * 1024 ** 2)
        self.assertEqual(host._ram_arg(["q", "-m", "8G"]), 8 * GIB)
        self.assertEqual(host._ram_arg(["q", "-m", "size=2G,slots=2"]), 2 * GIB)
        self.assertEqual(host._ram_arg(["q"]), 0)

    def test_running_vms_from_fake_proc(self):
        proc = tempfile.mkdtemp(dir=_TMP)
        for pid, argv in ((10, ["/usr/bin/qemu-system-x86_64", "-name", "guest=win11,debug-threads=on", "-m", "7G"]),
                          (11, ["/usr/bin/python3", "x.py"])):
            os.makedirs(os.path.join(proc, str(pid)))
            with open(os.path.join(proc, str(pid), "cmdline"), "wb") as f:
                f.write(b"\0".join(a.encode() for a in argv) + b"\0")
        self.assertEqual(host.running_vms(proc), [{"pid": 10, "name": "win11", "ram": 7 * GIB}])


class Background(unittest.TestCase):
    def test_tray_items_ids_positive_unique(self):
        from lmq import background
        vms = [{"name": "Tahoe", "state": "running"}, {"name": "Sonoma", "state": "stopped"},
               {"name": "Old", "state": "broken"}]
        items = background.tray_items(vms, lambda: 0, lambda n: n, lambda n: n, lambda: 0)
        ids = [i[0] for i in items]
        self.assertTrue(all(i > 0 for i in ids))
        self.assertEqual(len(ids), len(set(ids)))
        labels = [i[1] for i in items if i[1]]
        self.assertTrue(any("Tahoe" in x and "działa" in x for x in labels))
        stop = next(i for i in items if i[0] == 11)
        self.assertEqual(stop[2](), "Tahoe")               # Tahoe's item stops Tahoe
        start = next(i for i in items if i[0] == 13)
        self.assertEqual(start[2](), "Sonoma")
        self.assertFalse(any(i[0] == 15 for i in items))   # a broken VM gets no action

    def test_tray_has_quit(self):
        from lmq import background
        items = background.tray_items([], None, None, None, None, quit_all=lambda: "q")
        q = next(i for i in items if i[0] == 100)
        self.assertIn("Zakończ", q[1])
        self.assertEqual(q[2](), "q")

    def test_helper_process_checks(self):
        from lmq import desktop
        proc = tempfile.mkdtemp(dir=_TMP)
        def make(pid, argv, start_ticks):
            os.makedirs(os.path.join(proc, str(pid)))
            with open(os.path.join(proc, str(pid), "cmdline"), "wb") as f:
                f.write(b"\0".join(argv) + b"\0")
            fields = ["S"] + ["0"] * 18 + [str(start_ticks)] + ["0"] * 10
            with open(os.path.join(proc, str(pid), "stat"), "w") as f:
                f.write(f"{pid} (python3) " + " ".join(fields))
        with open(os.path.join(proc, "stat"), "w") as f:
            f.write("cpu 1 2 3\nbtime 1000\n")
        hz = os.sysconf("SC_CLK_TCK")
        make(10, [b"/usr/bin/python3", b"/usr/bin/linux-macos-qemu", b"--icon-sync-watch"], 50 * hz)
        make(11, [b"/usr/bin/python3", b"/usr/bin/other-app", b"--icon-sync-watch"], 50 * hz)
        make(12, [b"/usr/bin/python3", b"/usr/bin/linux-macos-qemu"], 50 * hz)
        self.assertTrue(desktop.is_helper_process(10, proc))
        self.assertFalse(desktop.is_helper_process(11, proc))   # never another app's process
        self.assertFalse(desktop.is_helper_process(12, proc))   # nor the app's window
        self.assertFalse(desktop.is_helper_process(99, proc))
        self.assertAlmostEqual(desktop.process_start(10, proc), 1050, places=3)
        code = tempfile.mkdtemp(dir=_TMP)
        mod = os.path.join(code, "m.py")
        open(mod, "w").close()
        os.utime(mod, (2000, 2000))                              # installed after the helper started
        self.assertTrue(desktop.outdated(10, proc, code))
        os.utime(mod, (1020, 1020))                              # installed before: it runs this code
        self.assertFalse(desktop.outdated(10, proc, code))

    def test_tray_items_empty(self):
        from lmq import background
        items = background.tray_items([], None, None, None, None)
        self.assertTrue(any(i[0] == 9 for i in items))

    def test_stopped_now(self):
        from lmq import background
        self.assertEqual(background.stopped_now({"a": "running", "b": "stopped", "c": "paused"},
                                                {"a": "stopped", "b": "stopped"}), ["a", "c"])
        self.assertEqual(background.stopped_now({"a": "running"}, {"a": "running"}), [])

    def test_tray_icons_exist(self):
        from lmq import background
        icons = os.path.join(HERE, "..", "data", "icons")
        for name in (background.TRAY_ICON, background.TRAY_ICON_RUNNING):
            self.assertTrue(os.path.isfile(os.path.join(icons, name + ".svg")), name)


class Terminal(unittest.TestCase):
    def test_terminal_argv(self):
        from lmq.terminal import terminal_argv
        have = {"ptyxis": "/usr/bin/ptyxis"}
        cmd = terminal_argv(["/x/reims-ctl", "view", "my mac"], which=have.get)
        self.assertEqual(cmd[:4], ["/usr/bin/ptyxis", "--", "bash", "-c"])
        self.assertIn("'my mac'", cmd[4])
        self.assertIsNone(terminal_argv(["a"], which=lambda _n: None))


class Translations(unittest.TestCase):
    def test_every_string_has_english(self):
        root = os.path.join(HERE, "..", "src", "lmq")
        missing = []
        for dirpath, _d, files in os.walk(root):
            for fn in files:
                if not fn.endswith(".py"):
                    continue
                with open(os.path.join(dirpath, fn), encoding="utf-8") as f:
                    s = f.read()
                for m in re.finditer(r'_\(\s*((?:"(?:[^"\\]|\\.)*"\s*)+)\)', s):
                    t = "".join(json.loads('"' + p + '"') for p in re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1)))
                    if t not in EN:
                        missing.append(t)
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
