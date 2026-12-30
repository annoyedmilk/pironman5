#!/bin/sh
# Build the Debian package: deploy/build-deb.sh [FILE]
set -eu
umask 022
cd "$(dirname "$0")/.."
out="${1:-dist/pironman5.deb}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
root="$tmp/root"

find pironman5 -type f \( -name '*.py' -o -path '*/static/[!.]*' \) \
    -exec install -D -m 0644 {} "$root/usr/lib/pironman5/{}" \;
install -D -m 0755 deploy/deb/pironman5 "$root/usr/bin/pironman5"
install -D -m 0644 -t "$root/usr/lib/systemd/system" deploy/*.service
install -D -m 0644 LICENSE "$root/usr/share/doc/pironman5/copyright"
mkdir -p "$root/usr/lib/modules-load.d" "$root/DEBIAN" "$(dirname "$out")"
echo i2c-dev > "$root/usr/lib/modules-load.d/pironman5.conf"  # config.txt enables the bus, this makes /dev/i2c-1

version="$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' pironman5/version.py)"
sed "s/@VERSION@/$version/" deploy/deb/control > "$root/DEBIAN/control"
install -m 0755 -t "$root/DEBIAN" deploy/deb/preinst deploy/deb/postinst deploy/deb/prerm deploy/deb/postrm
dpkg-deb --root-owner-group -Zxz --build "$root" "$out"
