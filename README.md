# Linux macOS QEMU

**A GNOME app for running macOS virtual machines on Linux, with GPU acceleration.**

> ✅ **Version 1.1.1.** Stable, now with a shared folder. Keep snapshots of any machine you care about, as with any VM.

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
| **Start / Shut down / Force stop / Resume** | `reims-ctl start` opens the VM in its own window, with live progress and a timer on the machine card. **Start without a window** (the arrow next to Start) runs it headless, and **Show in a terminal** opens its screen with `reims-ctl view`. Shut down quits macOS cleanly, and Force stop powers it off at once. Resume continues a VM that QEMU paused because the host disk was full |
| **Tabs per machine** | **Hardware** (CPUs, RAM, sound, network, SSH port, port forwards) · **Display** (Reims vGPU or VMware SVGA, GPU, 1–4 displays, resolution, refresh rate, borderless, keyboard and mouse tips) · **Devices** (the host's USB devices and whole disks, given to the VM with one switch, also while it runs) · **Disk** (disk file, folder, installer insert/eject) · **Snapshots** (take, restore, delete) · **Log** (QEMU log or serial console) · **More** (GNOME shortcut, bug report zip, OpenCore refresh, delete) |
| **Shared folder** | Devices tab: pick a Linux folder and choose **Read and write** or **Read only**. macOS mounts it at `/Volumes/shared` (virtio-9p). You run one command in the macOS Terminal once, and it then mounts by itself at every start. Read and write gives all Linux users write access to that folder, because macOS has a different user number. The app refuses your whole home folder, hidden settings folders and system folders |
| **Unsaved changes bar** | Setting changes are collected and applied with one `reims-ctl set`. They take effect at the next start |
| **New machine wizard** | Tabs **Source**, **Hardware**, **Display** and **Devices** (USB devices and whole disks, given to the machine right after it is made). A new machine never starts by itself: you start it with **Start** when it is set up. Source is one of: download from Apple (Tahoe 26 down to Big Sur 11; the recovery image is about 1 GB, a full offline installer 13–20 GB), your own installer image (`.dmg`, `.img`, `.iso`), or a disk that already has macOS. The `reims-ctl create` output is shown live, and the run can be stopped |
| **GNOME shortcut** | One switch adds a "macOS NAME" icon to the app menu that starts that VM directly |
| **Delete** | From the machine card, from a right-click on the list, or on the More tab. Choose between "list only" (keeps the files) and "delete everything" |
| **Tray icon** | Lists the machines with their state, starts and shuts them down, and opens the app, also while the app is closed (a session helper). A notification says when a machine stops. **Quit** (in the tray or the app's menu) ends the app and the tray helper; running machines keep running. Can be turned off in Settings |
| **Host check** | **Diagnosis** shows `reims-ctl doctor` as a checklist, with a copy button for each suggested `sudo` command, and **Update reims-ctl** runs `reims-ctl update` in a terminal. **GPU and memory** shows the GPUs a VM can use and the free RAM. **Downloads** lists the downloaded installers, with delete |
| **Memory guard** | Counts about 2 GiB that QEMU and the GPU library take beside the guest's RAM, and blocks a start when less than 4 GiB would stay free for the host: a host that swaps makes macOS stop answering the keyboard and mouse. Asks first when another QEMU VM is running |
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

## Known limitations

- Tested on one machine: AMD Ryzen with an NVIDIA RTX laptop GPU, Ubuntu with GNOME.
- Text from `reims-ctl doctor`, `gpus` and `snapshot list` is read by matching its layout, so a future
  Reims version that changes it may need an app update.
- Plugging displays in and out of a running VM (`reims-ctl displays`) and the arm64 (IPSW) VMs are not in the GUI.
- The shared folder uses macOS's own 9p driver. Tested with macOS 26.7; the driver is also in macOS 14, and other
  versions are not checked.
- In the shared folder, macOS sees every file as another user's. Creating files works, but a file whose mode gives
  others no write access (also one that macOS itself made there) may be read-only for programs that change it in place. The setup script
  of 1.1.1 tries to fix this; run it again after an update from 1.1.0. `macos-setup.log` in the folder says if it worked.
- The text of `reims-ctl usb` and `disks` is read by its layout too.

## Build and test

```bash
cd src
python3 -m unittest discover -s tests
./packaging/build-deb.sh
```

## Stack

Python 3 + GTK 4 / libadwaita, on top of `reims-ctl`. Shipped as a `.deb` package.

## Version history

- **1.1.1** — the macOS setup script checks whether files in the shared folder can be changed in place and, if not,
  tries mounting it with `noowners` (not confirmed on a real macOS yet). It leaves no test file behind, and the app
  refreshes an older script in the folder when it starts the machine.
- **1.1.0** — shared folder between Linux and macOS (virtio-9p, set through `reims-ctl set --extra-args`; your
  own extra arguments are kept).
- **1.0.0** — first stable version: the features of 0.3.2-alpha, tested in daily use, without the alpha label.
- **0.3.2-alpha** — **Quit** in the tray menu, and the app's own Quit (Ctrl+Q) ends the tray helper too;
  running machines keep running. A new helper replaces an older one (also the 0.2.x icon helper) after an
  upgrade, so only one runs.
- **0.3.1-alpha** — a new machine no longer starts by itself after it is made (no `--start`); the wizard has
  a **Devices** tab for USB devices and whole disks, given right after the machine is made.
- **0.3.0-alpha** — USB devices and whole disks, 1–4 displays, SSH port and port forwards; start progress,
  start without a window and `reims-ctl view` in a terminal; bug report, OpenCore refresh and `reims-ctl
  update`; a tray icon with the machines (also while the app is closed) and a notification when one stops;
  the memory guard counts QEMU's own share; AppStream metadata; CI on `actions/checkout@v5`.
- **0.2.0-alpha** — first public version. Licence GPL-3.0-or-later. The old plain-QEMU code is removed.
- **0.1.x** — the GUI moved to Reims vGPU, with tabs and delete from the card or list (private).
- **0.0.x** — first experiments with plain QEMU and a self-built OpenCore. macOS reset at the kernel
  handoff on AMD, which led to the move to Reims (private).

## License

[GPL-3.0-or-later](LICENSE). Copyright © 2026 JGu.

Reims vGPU is a separate project under its own licence (GPL-2.0-or-later OR LGPL-3.0-or-later).
This app only runs `reims-ctl` as a separate program and contains none of its code. macOS is Apple's
software under Apple's licence, and this project neither ships nor modifies it.
