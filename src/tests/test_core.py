"""Core tests (no GTK, no real VM): python3 -m unittest discover -s tests"""
import json
import os
import re
import socket
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
os.environ["LMQ_LANG"] = "pl"
_TMP = tempfile.mkdtemp(prefix="lmq-test-")
os.environ["XDG_DATA_HOME"] = os.path.join(_TMP, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(_TMP, "config")
os.environ["XDG_RUNTIME_DIR"] = os.path.join(_TMP, "run")

from lmq import host, qmp, runner, vm as vmmod  # noqa: E402
from lmq.i18n_en import EN  # noqa: E402

GIB = host.GIB


def _vm(**kw):
    d = dict(id="sonoma", name="Sonoma", opencore="/img/OpenCore.qcow2", installer="/img/BaseSystem.img")
    d.update(kw)
    return vmmod.VM(**d)


def _arg(argv, flag, contains=""):
    return [argv[i + 1] for i, a in enumerate(argv) if a == flag and contains in argv[i + 1]]


class Command(unittest.TestCase):
    def test_basic_shape(self):
        argv = _vm().command("qemu", ovmf_code="/fw/CODE.fd")
        self.assertEqual(argv[0], "qemu")
        self.assertIn("-enable-kvm", argv)
        self.assertEqual(_arg(argv, "-m"), ["4096M"])
        self.assertTrue(_arg(argv, "-cpu")[0].startswith("Haswell-noTSX,kvm=on,vendor=GenuineIntel"))
        self.assertEqual(_arg(argv, "-smp"), ["4,cores=4,sockets=1,threads=1"])
        self.assertTrue(_arg(argv, "-drive", "OpenCoreBoot")[0].startswith("id=OpenCoreBoot,if=none,snapshot=on"))
        self.assertTrue(_arg(argv, "-drive", "InstallMedia"))
        self.assertIn("user,id=net0,hostfwd=tcp:127.0.0.1:2222-:22", argv)
        self.assertIn("process=lmq-sonoma", _arg(argv, "-name")[0])
        self.assertFalse(any("applesmc" in a for a in argv))

    def test_installer_detached(self):
        argv = _vm(installer_attached=False).command("qemu", ovmf_code="/fw/CODE.fd")
        self.assertFalse(_arg(argv, "-drive", "InstallMedia"))

    def test_commas_escaped(self):
        argv = _vm(name="A, B", opencore="/x,y/oc.img", opencore_auto=False).command("qemu", ovmf_code="/fw/CODE.fd")
        self.assertTrue(_arg(argv, "-name")[0].startswith("A,, B,process="))
        self.assertIn("file=/x,,y/oc.img", _arg(argv, "-drive", "OpenCoreBoot")[0])

    def test_smc_key_only_when_given_and_redacted(self):
        key = "k" * 64
        argv = _vm().command("qemu", ovmf_code="/fw/CODE.fd", smc_key=key)
        self.assertIn(f"isa-applesmc,osk={key}", argv)
        self.assertFalse(any(key in a for a in runner._redact(argv)))

    def test_cpu_presets(self):
        self.assertTrue(_vm(cpu_preset="penryn").cpu_arg().startswith("Penryn,"))
        self.assertTrue(_vm().cpu_arg({"avx2"}).endswith(",-pcid"))
        self.assertFalse(_vm().cpu_arg({"avx2", "pcid"}).endswith(",-pcid"))
        self.assertEqual(_vm(cpu_preset="custom", cpu_custom=" Skylake ").cpu_arg(), "Skylake")
        self.assertEqual(vmmod.default_cpu_preset({"avx2"}), "haswell")
        self.assertEqual(vmmod.default_cpu_preset(set()), "penryn")

    def test_mac_is_stable_and_valid(self):
        a = _arg(_vm().command("q", ovmf_code="/c"), "-device", "netdev=net0")[0]
        b = _arg(_vm().command("q", ovmf_code="/c"), "-device", "netdev=net0")[0]
        self.assertEqual(a, b)
        self.assertRegex(a, r"mac=52:54:00(:[0-9a-f]{2}){3}$")

    def test_pretty_is_valid_shell(self):
        import shlex
        argv = _vm(name="It's mine").command("qemu", ovmf_code="/fw/CODE.fd")
        text = runner.pretty(argv)
        self.assertIn(" \\\n  -m 4096M", text)
        self.assertEqual(shlex.split(text.replace("\\\n", " ")), argv)

    def test_scope_cap(self):
        pre = runner.scope_prefix(_vm(ram_mib=6144), systemd_run="/usr/bin/systemd-run")
        self.assertIn(f"MemoryMax={6144 + runner.QEMU_OVERHEAD_MIB}M", pre)
        self.assertEqual(runner.scope_prefix(_vm(), systemd_run=""), [])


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


class Msrs(unittest.TestCase):
    def test_msrs_ignored(self):
        p = os.path.join(_TMP, "ignore_msrs")
        for val, exp in (("N\n", False), ("Y\n", True), ("1", True)):
            with open(p, "w") as f:
                f.write(val)
            self.assertIs(host.msrs_ignored(p), exp)
        self.assertIsNone(host.msrs_ignored(os.path.join(_TMP, "nope")))


class Storage(unittest.TestCase):
    def test_create_save_load_remove(self):
        vars_src = os.path.join(_TMP, "VARS.fd")
        with open(vars_src, "wb") as f:
            f.write(b"\0" * 16)
        calls = []

        def fake_run(argv, **_kw):
            calls.append(argv)
            open(argv[4], "wb").close()
            return type("R", (), {"returncode": 0, "stdout": "", "stderr": ""})()

        v = _vm(id=vmmod.unique_id("Sonoma 14!", set()), name="Sonoma 14!")
        self.assertEqual(v.id, "sonoma-14")
        orig = host.qemu_img
        host.qemu_img = lambda: "/usr/bin/qemu-img"
        try:
            vmmod.create(v, ovmf_vars=vars_src, run=fake_run)
        finally:
            host.qemu_img = orig
        self.assertEqual(calls[0][1:4], ["create", "-f", "qcow2"])
        self.assertEqual(calls[0][-1], "64G")
        self.assertTrue(os.path.isfile(v.vars_path))
        loaded = [x for x in vmmod.load_all() if x.id == "sonoma-14"][0]
        self.assertEqual(loaded.name, "Sonoma 14!")
        self.assertEqual(vmmod.unique_id("Sonoma 14", {"sonoma-14"}), "sonoma-14-2")
        vmmod.remove(loaded)
        self.assertFalse(os.path.exists(v.dir))

    def test_existing_disk_is_not_created(self):
        disk = os.path.join(_TMP, "mine.qcow2")
        with open(disk, "wb") as f:
            f.write(b"QFI\xfb" + b"\0" * 60)
        vars_src = os.path.join(_TMP, "VARS2.fd")
        open(vars_src, "wb").close()
        v = _vm(id="existing", disk=disk, disk_owned=False)
        vmmod.create(v, ovmf_vars=vars_src, run=lambda *a, **k: self.fail("qemu-img must not run"))
        self.assertIn(f"format=qcow2,file={disk}", " ".join(v.command("q", ovmf_code="/c")))
        vmmod.remove(v)
        self.assertTrue(os.path.exists(disk))           # the user's disk survives

    def test_remove_refuses_outside_vms_dir(self):
        v = _vm(id="../../outside")
        target = os.path.realpath(v.dir)
        os.makedirs(target, exist_ok=True)
        vmmod.remove(v)
        self.assertTrue(os.path.exists(target))

    def test_from_dict_ignores_unknown(self):
        v = vmmod.VM.from_dict({"id": "a", "name": "A", "future_field": 1})
        self.assertEqual(v.name, "A")

    def test_free_ssh_port(self):
        self.assertEqual(vmmod.free_ssh_port([_vm(ssh_port=2222), _vm(ssh_port=2223)]), 2224)

    def test_problems(self):
        p = _vm(opencore="", opencore_auto=False).problems(ovmf=("/c", "/v"), qemu="/q")
        self.assertTrue(any("OpenCore" in x for x in p))
        p = _vm(opencore="").problems(ovmf=("/c", "/v"), qemu="/q")      # automatic: built on start
        self.assertFalse(any("OpenCore" in x for x in p))


class QMP(unittest.TestCase):
    def test_execute_skips_events(self):
        path = os.path.join(_TMP, "q.sock")
        srv = socket.socket(socket.AF_UNIX)
        srv.bind(path)
        srv.listen(1)
        got = []

        def serve():
            c, _ = srv.accept()
            f = c.makefile("rwb")
            f.write(b'{"QMP": {"version": {}}}\n')
            f.flush()
            for reply in (b'{"return": {}}\n', b'{"event": "X"}\n{"return": {"status": "running"}}\n'):
                got.append(json.loads(f.readline()))
                f.write(reply)
                f.flush()
            c.close()

        t = threading.Thread(target=serve)
        t.start()
        self.assertEqual(qmp.execute(path, "query-status"), {"status": "running"})
        t.join()
        srv.close()
        self.assertEqual([g["execute"] for g in got], ["qmp_capabilities", "query-status"])

    def test_no_socket(self):
        with self.assertRaises(qmp.QMPError):
            qmp.execute(os.path.join(_TMP, "missing.sock"), "quit")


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
        missing += [v[0] for v in vmmod.CPU_PRESETS.values() if v[0] not in EN]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
