"""App settings (~/.config/linux-macos-qemu/settings.json)."""
import json
import os

DIR = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "linux-macos-qemu")
FILE = os.path.join(DIR, "settings.json")
DEFAULTS = {
    "theme": "aurora",       # system | aurora
    "language": "auto",      # auto | pl | en
    "smc_key": "",           # optional Apple SMC key (64 characters) the user provides; never shipped
}


def load():
    try:
        with open(FILE, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    return {**DEFAULTS, **{k: v for k, v in data.items() if k in DEFAULTS}}


def save(values):
    os.makedirs(DIR, exist_ok=True)
    data = {**load(), **values}
    tmp = FILE + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, FILE)
