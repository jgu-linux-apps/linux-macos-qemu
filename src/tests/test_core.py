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
        ok, _m, d = host.memory_check(4096, mem={"total": 14 * GIB, "available": 9 * GIB}, others=[])
        self.assertTrue(ok)
        self.assertEqual(d["left"], 5 * GIB)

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
