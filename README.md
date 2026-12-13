# Linux macOS QEMU

**A GNOME app for running macOS virtual machines on Linux, with GPU acceleration.**

> ⚠️ **Alpha.** This is an early test version. Expect rough edges, and keep backups (snapshots) of any machine you care about.

> 🧩 **This is only a GUI front end.** All the real work (QEMU, OpenCore, the virtual GPU with Metal drivers, sound and display windows) is done by
> [**Reims vGPU**](https://github.com/steelbrain/reims-vgpu) and its command-line tool `reims-ctl`, by its own authors.
> This app gives `reims-ctl` a window, buttons and safety checks. It never edits a virtual machine itself.
> Every change runs as a visible `reims-ctl` command. Without Reims installed, the app does nothing useful.

> 🍎 **About Apple.** Apple's macOS licence allows macOS virtual machines **only on Apple-branded hardware**.
> Running macOS on a regular PC is exactly the kind of experiment Apple does not allow 😉. This project is
> for learning and tinkering. Check that your own use fits the licence. When you choose to download macOS,
> `reims-ctl` gets the installer from Apple's servers, and the app shows the size and asks you first.

Part of the **JGu Linux Apps** series. Created by: JGu · Supported by Claude.

| Machine (dark) | Machine (light) |
|---|---|
| ![Snapshots of a machine, dark theme](docs/screenshots/machine-dark.png) | ![Hardware settings, light theme](docs/screenshots/machine-light.png) |

| New machine | Host check |
|---|---|
| ![New machine wizard](docs/screenshots/new-machine-light.png) | ![Host check: GPUs and memory](docs/screenshots/host-check-dark.png) |

## Features

| Area | What it does |
|---|---|
| **Machines** | Every Reims VM with its state (stopped, running, paused, broken), refreshed every few seconds |
| **Start / Shut down / Force stop / Resume** | `reims-ctl start` opens the VM in its own window. Shut down quits macOS cleanly, and Force stop powers it off at once. Resume continues a VM that QEMU paused because the host disk was full |
| **Tabs per machine** | **Hardware** (CPUs, RAM, sound, network) · **Display** (Reims vGPU or VMware SVGA, GPU, resolution, refresh rate, borderless) · **Disk** (disk file, folder, installer insert/eject) · **Snapshots** (take, restore, delete) · **Log** (QEMU log or serial console) · **More** (GNOME shortcut, delete) |
| **Unsaved changes bar** | Setting changes are collected and applied with one `reims-ctl set`. They take effect at the next start |
| **New machine wizard** | Tabs **Source**, **Hardware** and **Display**. Source is one of: download from Apple (Tahoe 26 down to Big Sur 11; the recovery image is about 1 GB, a full offline installer 13–20 GB), your own installer image (`.dmg`, `.img`, `.iso`), or a disk that already has macOS. The `reims-ctl create` output is shown live, and the run can be stopped |
| **GNOME shortcut** | One switch adds a "macOS NAME" icon to the app menu that starts that VM directly |
| **Delete** | From the machine card, from a right-click on the list, or on the More tab. Choose between "list only" (keeps the files) and "delete everything" |
| **Host check** | **Diagnosis** shows `reims-ctl doctor` as a checklist, with a copy button for each suggested `sudo` command. **GPU and memory** shows the GPUs a VM can use and the free RAM. **Downloads** lists the downloaded installers, with delete |
| **Memory guard** | Blocks a start when less than 4 GiB of RAM would stay free for the host, and asks first when another QEMU VM is running |
| **Languages** | English and Polish |
| **Aurora theme** | Light and dark, themed title bar, light and dark icon |

The app reads `reims-ctl list --json` and each VM's `vm.toml` to show what is there. The VMs live where
Reims keeps them: `~/.local/share/reims-ctl/vms`.

## Install

1. **Install Reims vGPU first** (it builds its own QEMU, so it takes a while):

   ```bash
   git clone https://github.com/steelbrain/reims-vgpu ~/reims-vgpu && cd ~/reims-vgpu && ./scripts/install-ctl.sh
   ```

   The app shows this command, with a copy button, when it cannot find `reims-ctl`.

2. **Install this app** from the `.deb` on the [Releases](../../releases) page:

   ```bash
   sudo apt install ./linux-macos-qemu_*_all.deb
   ```

3. Open **Linux macOS QEMU**, click the gear button for **Host check** and fix anything marked red.
   Sudo commands are only shown for you to copy, never run by the app.

## Requirements

- Ubuntu (or another Debian-based distribution) with GNOME
- A CPU with hardware virtualisation and access to `/dev/kvm`
- Reims vGPU (`reims-ctl` in `PATH` or `~/.cargo/bin`) with a Vulkan GPU it supports
- Python 3.11+, GTK 4, libadwaita 1.5+

## Known limitations (alpha)

- Tested on one machine: AMD Ryzen with an NVIDIA RTX laptop GPU, Ubuntu with GNOME.
- Text from `reims-ctl doctor`, `gpus` and `snapshot list` is read by matching its layout, so a future
  Reims version that changes it may need an app update.
- No USB passthrough, disk passthrough or multi-display settings in the GUI yet (`reims-ctl` has them).

## Build and test

```bash
cd src
python3 -m unittest discover -s tests
./packaging/build-deb.sh
```

## Stack

Python 3 + GTK 4 / libadwaita, on top of `reims-ctl`. Shipped as a `.deb` package.

## Version history

- **0.2.0-alpha** — first public version. Licence GPL-3.0-or-later. The old plain-QEMU code is removed.
- **0.1.x** — the GUI moved to Reims vGPU, with tabs and delete from the card or list (private).
- **0.0.x** — first experiments with plain QEMU and a self-built OpenCore. macOS reset at the kernel
  handoff on AMD, which led to the move to Reims (private).

## License

[GPL-3.0-or-later](LICENSE). Copyright © 2026 JGu.

Reims vGPU is a separate project under its own licence (GPL-2.0-or-later OR LGPL-3.0-or-later).
This app only runs `reims-ctl` as a separate program and contains none of its code. macOS is Apple's
software under Apple's licence, and this project neither ships nor modifies it.
