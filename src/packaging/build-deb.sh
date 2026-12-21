#!/bin/bash
# Builds the .deb: dist/linux-macos-qemu_<version>_all.deb
set -euo pipefail
cd "$(dirname "$0")/.."
PKG=linux-macos-qemu
APP_ID=io.github.jgu.LinuxMacosQemu
VERSION=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' src/lmq/__init__.py)
# 0.2.0-alpha -> 0.2.0~alpha, which Debian sorts before 0.2.0
DEBVER=${VERSION/-/\~}
ROOT=$(mktemp -d)
trap 'rm -rf "$ROOT"' EXIT

install -d "$ROOT/DEBIAN" "$ROOT/usr/bin" "$ROOT/usr/share/$PKG" "$ROOT/usr/share/applications" \
  "$ROOT/usr/share/icons/hicolor/scalable/apps" "$ROOT/etc/xdg/autostart" "$ROOT/usr/share/doc/$PKG" \
  "$ROOT/usr/share/metainfo"

cp -r src data "$ROOT/usr/share/$PKG/"
find "$ROOT/usr/share/$PKG" -name __pycache__ -prune -exec rm -rf {} +
chmod -R u=rwX,go=rX "$ROOT/usr/share/$PKG"
rm -rf "$ROOT/usr/share/$PKG/data/applications" "$ROOT/usr/share/$PKG/data/autostart" \
  "$ROOT/usr/share/$PKG/data/icons/hicolor" "$ROOT/usr/share/$PKG/data/metainfo"
install -m 755 bin/$PKG "$ROOT/usr/bin/$PKG"
install -m 644 data/applications/$APP_ID.desktop "$ROOT/usr/share/applications/"
install -m 644 data/autostart/$PKG-iconsync.desktop "$ROOT/etc/xdg/autostart/"
install -m 644 data/icons/hicolor/scalable/apps/$APP_ID.svg "$ROOT/usr/share/icons/hicolor/scalable/apps/"
install -m 644 data/metainfo/$APP_ID.metainfo.xml "$ROOT/usr/share/metainfo/"
README=../README.md; [ -f README.md ] && README=README.md
install -m 644 "$README" "$ROOT/usr/share/doc/$PKG/README.md"
if [ -f LICENSE ]; then LIC=LICENSE; elif [ -f ../LICENSE ]; then LIC=../LICENSE; else LIC=; fi
if [ -n "$LIC" ]; then
  { printf 'Linux macOS QEMU\nCopyright (c) 2026 JGu\nLicense: GPL-3.0-or-later\n\n'; cat "$LIC"; } \
    > "$ROOT/usr/share/doc/$PKG/copyright"
  chmod 644 "$ROOT/usr/share/doc/$PKG/copyright"
else
  printf 'Linux macOS QEMU\nCopyright (c) 2026 JGu\nLicense: GPL-3.0-or-later\n' > "$ROOT/usr/share/doc/$PKG/copyright"
  chmod 644 "$ROOT/usr/share/doc/$PKG/copyright"
fi

SIZE=$(du -sk "$ROOT/usr" "$ROOT/etc" | awk '{s+=$1} END {print s}')
cat > "$ROOT/DEBIAN/control" <<CTL
Package: $PKG
Version: $DEBVER
Section: otherosfs
Priority: optional
Architecture: all
Installed-Size: $SIZE
Maintainer: JGu <jaroslawguza83@gmail.com>
Homepage: https://github.com/jgu-linux-apps/linux-macos-qemu
Depends: python3 (>= 3.11), python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1 (>= 1.5), librsvg2-common, acl
Description: Linux macOS QEMU – GUI for macOS VMs on Reims vGPU
 A graphical front end for Reims vGPU (reims-ctl): create macOS virtual
 machines (macOS downloaded from Apple by reims-ctl after you agree, your
 own installer image, or an existing disk), start, shut down and force stop
 them (with live start progress, or without a window), change CPUs, RAM,
 GPU, displays and resolution, insert and eject installers, give a machine
 USB devices, whole disks and a shared folder, set port forwards and the SSH port, take and
 restore snapshots, make bug reports, add a GNOME app-menu shortcut per
 machine and run the host check. A tray icon lists the machines also while
 the app is closed. A memory guard keeps at least 4 GiB free for the host
 beside QEMU's own share.
 Needs reims-ctl, installed separately from its source repository.
 Apple's macOS licence allows macOS virtual machines only on Apple hardware.
CTL

cat > "$ROOT/DEBIAN/postinst" <<'S2'
#!/bin/sh
set -e
if [ "$1" = "configure" ]; then
  command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -f /usr/share/icons/hicolor || true
  command -v update-desktop-database >/dev/null && update-desktop-database -q /usr/share/applications || true
fi
exit 0
S2
cat > "$ROOT/DEBIAN/postrm" <<'S2'
#!/bin/sh
set -e
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -f /usr/share/icons/hicolor || true
command -v update-desktop-database >/dev/null && update-desktop-database -q /usr/share/applications || true
exit 0
S2
chmod 755 "$ROOT/DEBIAN/postinst" "$ROOT/DEBIAN/postrm"
printf '%s\n' "/etc/xdg/autostart/$PKG-iconsync.desktop" > "$ROOT/DEBIAN/conffiles"

mkdir -p dist
dpkg-deb --root-owner-group --build "$ROOT" "dist/${PKG}_${VERSION}_all.deb" >/dev/null
echo "dist/${PKG}_${VERSION}_all.deb"
