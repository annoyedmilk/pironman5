# Pironman 5

Service and web dashboard for the
[SunFounder Pironman 5 case](https://www.sunfounder.com/products/pironman-5-nvme-m-2-ssd-pcie-mini-pc-case-for-raspberry-pi-5)
on a Raspberry Pi 5. It controls the LEDs, the display and the case fans, shows
live metrics and keeps a history. One Python package, one config file, and
`psutil` as the only dependency.

![Pironman 5 dashboard](webview.png)

## Install

On Raspberry Pi OS, 64-bit, Bookworm or later, or on Ubuntu 24.04 or later:

```bash
sudo apt install git curl
git clone https://github.com/annoyedmilk/pironman5.git
cd pironman5
sudo ./deploy/install.sh
sudo reboot
```

To update, run `git pull` and then the installer again. The installer:

- Enables SPI, I2C and the IR receiver in `config.txt`.
- Sets `POWER_OFF_ON_HALT=1` in the bootloader config, unless the option is
  already set, so the case fans stop when the Pi is off.
- Gives the service access to the power reading on Ubuntu, with a udev rule.
- Installs the package with [uv](https://docs.astral.sh/uv/), which it downloads
  if it is absent.
- Installs and starts two systemd units. `pironman5` is the service.
  `pironman5-sdslot` releases an empty SD card slot, which delays a shutdown
  otherwise.

## Dashboard and port

The dashboard is on `http://<address of the Pi>:34001`. To use a different port:

```bash
sudo pironman5 config --set web.port 8080
sudo systemctl restart pironman5
```

`web.host` is the listen address. The default `0.0.0.0` is all interfaces. The
dashboard has no login, so do not make it available from the internet.

## Uninstall

```bash
sudo systemctl disable --now pironman5 pironman5-sdslot
sudo rm -rf /opt/pironman5 /usr/local/bin/pironman5 \
    /etc/systemd/system/pironman5.service /etc/systemd/system/pironman5-sdslot.service \
    /etc/udev/rules.d/05-pironman5.rules /etc/modules-load.d/pironman5.conf
sudo systemctl daemon-reload
sudo userdel pironman5
sudo rm -rf /etc/pironman5 /var/lib/pironman5   # the settings and the history
```

The changes in `config.txt` and in the bootloader config stay. After a reboot
the case fans run all the time, because no service controls them.

## Files

| Path                         | Content                                  |
|------------------------------|------------------------------------------|
| `/etc/pironman5/config.json` | configuration, with `web.port`           |
| `/var/lib/pironman5`         | metrics history (SQLite)                 |
| `/opt/pironman5/venv`        | the installed package                    |
| `/usr/local/bin/pironman5`   | link to the CLI                          |

For the log, use `journalctl -u pironman5`.

## Configuration

Most settings are in the dashboard and apply immediately. All of them are in
the config file, and the CLI can set them:

```bash
pironman5 config                                # show the config
sudo pironman5 config --set rgb.color '#ff0000' # change a value
sudo systemctl restart pironman5                # apply a change of the CLI
```

| Section   | Keys                                                                                    |
|-----------|-----------------------------------------------------------------------------------------|
| `system`  | `temperature_unit`, `data_interval`, `log_level`                                        |
| `rgb`     | `enable`, `led_count`, `sync`, `color`, `colors`, `brightness`, `speed`, `style`        |
| `fan`     | `mode` (`off`, `on`, `auto`), `on_temp`, `gpio_pin`                                     |
| `oled`    | `enable`, `rotation`, `sleep_timeout`, `brightness`                                     |
| `history` | `enable`, `retention_days`, `db_path`                                                   |
| `web`     | `enable`, `host`, `port`                                                                |

The display goes off after 5 minutes, because an OLED that is always on burns
in. The button on the copy of the display in the dashboard wakes it, and so does
a change of a display setting. `oled.sleep_timeout` is the time in seconds, and
0 keeps the display on. An update does not change the values in an existing
config file.

Only the CLI or the file can change `fan.gpio_pin`, `history.db_path`,
`web.host` and `web.port`. `--config PATH` or `PIRONMAN5_CONFIG` selects a
different file.

## Hardware

| Part          | Interface                | Notes                                     |
|---------------|--------------------------|-------------------------------------------|
| LEDs          | SPI, `/dev/spidev0.0`    | 4 WS2812B                                 |
| Display       | I2C, `/dev/i2c-1`, `0x3C`| SSD1306, 128x64                           |
| Case fans     | GPIO 6                   | on or off, no speed signal                |
| CPU fan       | fan header of the Pi     | the firmware controls it, read only       |
| IR receiver   | GPIO 13                  | enabled for the OS, not used by the service |

## HTTP API

| Method | Path                       | Purpose                             |
|--------|----------------------------|-------------------------------------|
| GET    | `/api/v1/status`           | metrics and hardware state          |
| WS     | `/api/v1/stream`           | live metrics                        |
| GET    | `/api/v1/history?range=1h` | history: 10m, 1h, 6h, 24h, 7d, 30d  |
| GET    | `/api/v1/config`           | current config                      |
| PATCH  | `/api/v1/config`           | change the config                   |

## Development

Mock mode needs no hardware and runs on any Linux or macOS computer:

```bash
uv run pironman5 run --mock
uv run pytest
uv run ruff check
```

## License

[MIT](LICENSE)
