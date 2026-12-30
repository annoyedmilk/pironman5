#!/bin/sh
# Build the package from this checkout and install it: sudo ./deploy/install.sh
set -eu
if [ "$(id -u)" -ne 0 ]; then
    echo "Please run as root: sudo ./deploy/install.sh" >&2
    exit 1
fi
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
chmod 755 "$tmp"  # apt reads the file as its own user
"$(dirname "$0")/build-deb.sh" "$tmp/pironman5.deb"
apt-get install -y --reinstall --allow-downgrades "$tmp/pironman5.deb"
