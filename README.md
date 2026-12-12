# Linux macOS QEMU

A GNOME app for Ubuntu that creates, runs and manages macOS virtual machines with GPU acceleration.
It is a graphical front end for [Reims vGPU](https://github.com/steelbrain/reims-vgpu) (`reims-ctl`), which
does the actual work: its own QEMU build, OpenCore, a virtual GPU with macOS Metal drivers, sound
through PipeWire and a window for each display.

Part of the **JGu Linux Apps** series. Created by: JGu · Supported by Claude.

> **Status:** 0.1.0, early development. Not released yet.

> **Apple's licence.** Apple's macOS licence allows macOS virtual machines only on Apple-branded hardware.
> Check that your use fits it. When you choose to download macOS, `reims-ctl` gets the installer from
> Apple's servers, and the app shows the size and asks first.

## Features

| Area | What it does |
|---|---|
| **Machines** | Every Reims VM with its state (stopped, running, paused, broken), refreshed every few seconds |
| **New machine wizard** | Name. macOS source: download from Apple (Tahoe 26 down to Big Sur 11; the recovery image is about 1 GB, a full offline installer 13–20 GB), your own installer image, or a disk that already has macOS. Also CPUs, RAM, disk size, GPU, graphics, window resolution and refresh rate, sound, network, and "start right away". Shows `reims-ctl create` output live, and the run can be stopped |
| **Start / Shut down / Force stop / Resume** | `reims-ctl start` opens the VM's own window. Shut down quits macOS cleanly, and Force stop powers it off at once. Resume continues a VM that QEMU paused because the host disk was full |
| **Settings** | CPUs, RAM, graphics (Reims vGPU or VMware SVGA), GPU, resolution, refresh rate, borderless, sound and network. Changes are applied with `reims-ctl set` and take effect at the next start |
| **Installer** | Insert an ISO, DMG or IMG (a DMG is converted), and eject it after macOS is installed |
| **Snapshots** | Take, restore and delete snapshots of a stopped VM |
| **GNOME shortcut** | One switch adds a "macOS NAME" icon to the app menu that starts the VM directly |
| **Host check** | `reims-ctl doctor` as a checklist, with a copy button for each suggested sudo command. Also the GPUs a VM can use and the downloaded installers (with delete) |
| **Memory guard** | Blocks a start when less than 4 GiB of RAM would stay free for the host, and asks first when another QEMU VM is running |
| **Log** | The end of the VM's QEMU log or its serial console |
| **Aurora theme** | Light and dark, themed title bar, light and dark icon |

The app never edits a VM itself. It reads `reims-ctl list --json` and each VM's `vm.toml`, and every change
goes through a `reims-ctl` command. The VMs live where Reims keeps them: `~/.local/share/reims-ctl/vms`.

## Install Reims first

The app needs `reims-ctl`. If it is not installed, the app shows this command to copy:

```bash
git clone https://github.com/steelbrain/reims-vgpu ~/reims-vgpu && cd ~/reims-vgpu && ./scripts/install-ctl.sh
```

Then open **Host check** in the app (gear button) and fix anything marked red. Sudo commands are only
shown, never run by the app.

## Requirements

- Ubuntu with GNOME and a CPU with hardware virtualisation (`/dev/kvm`)
- Reims vGPU (`reims-ctl` in `PATH` or `~/.cargo/bin`)
- Python 3.11+, GTK 4, libadwaita

## Earlier versions

Versions 0.0.1–0.0.4 ran plain QEMU with an OpenCore image built by the app. On an AMD host macOS reset
at the kernel handoff, so 0.1.0 moved to Reims. That code (`vm.py`, `opencore.py`, `runner.py`, `qmp.py`)
is still in the source tree, but the app does not use it.

## Build and test

```bash
cd src
python3 -m unittest discover -s tests
./packaging/build-deb.sh
```

## Stack

Python 3 + GTK 4 / libadwaita on top of `reims-ctl`. Shipped as a `.deb` package.

## License

To be decided.
