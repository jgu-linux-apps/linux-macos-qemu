"""A minimal QMP (QEMU Machine Protocol) client over a unix socket."""
import json
import socket


class QMPError(Exception):
    pass


def execute(path, command, arguments=None, timeout=3.0):
    """Connect, negotiate capabilities, run one command and return its "return" value."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(path)
        f = s.makefile("rwb")
        _read(f)                                         # greeting
        _send(f, {"execute": "qmp_capabilities"})
        _reply(f)
        msg = {"execute": command}
        if arguments:
            msg["arguments"] = arguments
        _send(f, msg)
        return _reply(f)
    except (OSError, ValueError) as e:
        raise QMPError(str(e)) from e
    finally:
        s.close()


def _send(f, obj):
    f.write(json.dumps(obj).encode() + b"\n")
    f.flush()


def _read(f):
    line = f.readline()
    if not line:
        raise QMPError("QEMU zamknął połączenie")
    return json.loads(line)


def _reply(f):
    while True:
        m = _read(f)
        if "return" in m:
            return m["return"]
        if "error" in m:
            raise QMPError(m["error"].get("desc", "błąd QMP"))
        # anything else is an asynchronous event: skip it
