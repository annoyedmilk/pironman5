#!/usr/bin/env bash
#
# Installer for the Pironman 5 service on Raspberry Pi OS (64-bit, Bookworm or later)
# and Ubuntu (24.04 or later).
# Run from a checkout of this repository: sudo ./deploy/install.sh
#
# It enables the buses and the IR receiver in config.txt, sets POWER_OFF_ON_HALT=1
# in the bootloader config, creates a dedicated service user, adds a udev rule for
# vcgencmd where the OS has none, installs the locked packages into a virtualenv
# under /opt/pironman5, links the CLI into /usr/local/bin, installs the systemd
# units, then enables the service. If uv is absent, its upstream install script is
# downloaded and run.

set -euo pipefail
umask 022  # the service user must be able to read the files

PREFIX=/opt/pironman5
CONFIG_DIR=/etc/pironman5
SERVICE_USER=pironman5
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ $EUID -ne 0 ]]; then
    echo "Please run as root: sudo ./deploy/install.sh" >&2
    exit 1
fi

echo "==> Enabling SPI, I2C and the IR receiver in config.txt"
CONFIG_TXT=/boot/firmware/config.txt
# Versions before 0.3.0 added an overlay that is not used any more.
sed -i '/^dtoverlay=sunfounder-pironman5$/d' "$CONFIG_TXT"
# The IR receiver of the case is on GPIO 13.
IR_OVERLAY="dtoverlay=gpio-ir,gpio_pin=13"
MISSING=()
for line in "dtparam=spi=on" "dtparam=i2c_arm=on" "$IR_OVERLAY"; do
    grep -qxF "$line" "$CONFIG_TXT" || MISSING+=("$line")
done
# The file can end in a section for another model, or without a newline.
if ((${#MISSING[@]})); then
    printf '%s\n' "" "[all]" "${MISSING[@]}" >> "$CONFIG_TXT"
fi
# config.txt enables the I2C bus, but this module makes /dev/i2c-1.
echo i2c-dev > /etc/modules-load.d/pironman5.conf
modprobe i2c-dev || echo "    cannot load i2c-dev, reboot to use the display" >&2

echo "==> Setting POWER_OFF_ON_HALT=1 in the bootloader config"
# In halt the Pi 5 keeps 3.3 V on and GPIO6 goes back to its pull-up, so the case fans run.
BOOT_CONF="$(mktemp)"
if ! rpi-eeprom-config > "$BOOT_CONF" 2>/dev/null; then
    echo "    cannot read the bootloader config, skipped" >&2
elif ! grep -q '^POWER_OFF_ON_HALT=' "$BOOT_CONF"; then  # a value that the user set stays
    printf '\n[all]\nPOWER_OFF_ON_HALT=1\n' >> "$BOOT_CONF"
    rpi-eeprom-config --apply "$BOOT_CONF" || echo "    cannot write the bootloader config, skipped" >&2
fi
rm -f "$BOOT_CONF"

echo "==> Creating service user '$SERVICE_USER'"
id -u "$SERVICE_USER" &>/dev/null || useradd --system --no-create-home --shell /usr/sbin/nologin "$SERVICE_USER"
# On Ubuntu the group dialout owns the GPIO, SPI and I2C devices.
for grp in spi i2c gpio video dialout; do
    getent group "$grp" >/dev/null && usermod -aG "$grp" "$SERVICE_USER" || true
done
# vcgencmd reads the power and the warnings through this device. Ubuntu has no rule for it, so only root can
# open it. Give it to the service only: /dev/vcio can also write the OTP memory. A rule of the OS comes later
# and wins.
VCIO=/dev/vcio
[[ -c /dev/vcio_gencmd ]] && VCIO=/dev/vcio_gencmd  # newer kernels, for vcgencmd only
if [[ -c $VCIO ]] && ! runuser -u "$SERVICE_USER" -- test -w "$VCIO"; then
    echo "KERNEL==\"${VCIO##*/}\", GROUP=\"$SERVICE_USER\", MODE=\"0660\"" > /etc/udev/rules.d/05-pironman5.rules
    { udevadm control --reload && udevadm trigger --settle "$VCIO"; } \
        || echo "    cannot apply the rule for $VCIO, reboot to see the power" >&2
fi

echo "==> Ensuring uv is available"
# sudo does not put ~/.local/bin on PATH, so also look where the uv installer puts it.
UV="$(command -v uv || echo "$HOME/.local/bin/uv")"
if [[ ! -x $UV ]]; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
fi

echo "==> Installing the package into $PREFIX/venv"
# A Python that uv manages is in the home of root, where the service user cannot read it.
UV_PROJECT_ENVIRONMENT="$PREFIX/venv" "$UV" sync --project "$REPO_DIR" --frozen --no-dev \
    --no-editable --no-managed-python --reinstall-package pironman5
ln -sf "$PREFIX/venv/bin/pironman5" /usr/local/bin/pironman5
# setuptools writes these into the checkout, with root as the owner.
rm -rf "$REPO_DIR/build" "$REPO_DIR/pironman5.egg-info"

echo "==> Installing config and service"
mkdir -p "$CONFIG_DIR"
chown "$SERVICE_USER:$SERVICE_USER" "$CONFIG_DIR"
install -m 0644 "$REPO_DIR/deploy/pironman5.service" /etc/systemd/system/pironman5.service
install -m 0644 "$REPO_DIR/deploy/pironman5-sdslot.service" /etc/systemd/system/pironman5-sdslot.service

systemctl daemon-reload
systemctl enable pironman5 pironman5-sdslot
systemctl restart pironman5 pironman5-sdslot

echo
ADDR="$(hostname -I 2>/dev/null | awk '{print $1}')" || true
PORT="$(pironman5 config --config "$CONFIG_DIR/config.json" | sed -n 's/.*"port": \([0-9]*\).*/\1/p')"
echo "Done. The dashboard is on http://${ADDR:-$(hostname)}:$PORT"
echo "The port is web.port in $CONFIG_DIR/config.json."
echo "Reboot so the changes of config.txt and the bootloader config take effect."
