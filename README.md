# Pironman 5

See how your Raspberry Pi 5 is doing, and control the lights, the display and
the fans of its
[Pironman 5 case](https://www.sunfounder.com/products/pironman-5-nvme-m-2-ssd-pcie-mini-pc-case-for-raspberry-pi-5),
from any browser at home.

![The dashboard and its settings, in light and dark](preview.webp)

## Set up

You need Raspberry Pi OS (64-bit, Bookworm or later) or Ubuntu 24.04 or later.
If the SunFounder software is installed, uninstall it first.

1. Download and install the package:

   ```bash
   curl -Lo /tmp/pironman5.deb https://github.com/annoyedmilk/pironman5/releases/latest/download/pironman5.deb
   sudo apt update && sudo apt install /tmp/pironman5.deb
   ```

2. Restart the Pi: `sudo reboot`
3. In a browser, open the address that the installation shows, for example
   `http://192.168.1.20:34001`.

To update, do step 1 again. Your settings and your history stay, also when you
come from a version before 0.4.0.

## Use the dashboard

**Overview** shows the Pi now, and its history of up to 30 days. Move
the pointer over a graph to read the values.

**Yellow lines in the graphs** show when the Pi had a problem: low voltage,
throttling, a CPU speed limit or too much heat. The text above the graphs tells
you when it was, and what you can do. A common cause is a weak power
supply. A Pi 5 is made for one with 5 V and 5 A.

**Settings** apply immediately. The display goes to sleep after 5 minutes,
because a picture that is always on burns in. To wake it, click its copy in the
dashboard. The case has no button for this.

The dashboard has no password. Use it only in your own network.

## Change more settings

The command `pironman5 config` shows all settings. To change one, for example the
port of the dashboard:

```bash
sudo pironman5 config --set web.port 8080
sudo systemctl restart pironman5
```

| Section   | Settings                                                                         |
|-----------|----------------------------------------------------------------------------------|
| `system`  | `temperature_unit`, `data_interval`, `log_level`                                 |
| `rgb`     | `enable`, `led_count`, `sync`, `color`, `colors`, `brightness`, `speed`, `style` |
| `fan`     | `mode`, `on_temp`, `gpio_pin`                                                    |
| `oled`    | `enable`, `rotation`, `sleep_timeout`, `brightness`                              |
| `history` | `enable`, `retention_days`, `db_path`                                            |
| `web`     | `enable`, `host`, `port`                                                         |

## If something does not work

- Read the log: `journalctl -u pironman5`
- Restart the service: `sudo systemctl restart pironman5`
- Still no luck? [Open an issue](https://github.com/annoyedmilk/pironman5/issues)
  and add the log.

## Uninstall

`sudo apt remove pironman5` keeps your settings, `sudo apt purge pironman5`
deletes them too. After a restart the case fans run all the time, because nothing
controls them.

## For developers

The service is one Python package, and `psutil` is its only dependency. It also
runs without a Pi:

```bash
uv run pironman5 run --mock
uv run pytest
uv run ruff check
sudo ./deploy/install.sh   # on a Pi: build the package and install it
```

| Part         | Interface                                             |
|--------------|-------------------------------------------------------|
| LEDs         | SPI, `/dev/spidev0.0`, 4 WS2812B                      |
| Display      | I2C, `/dev/i2c-1`, address `0x3C`, SSD1306, 128x64    |
| Case fans    | GPIO 6, on or off                                     |
| CPU fan      | the firmware controls it, read only                   |
| IR receiver  | GPIO 13, enabled for the OS, not used by the service  |

| API                            | Purpose                                 |
|--------------------------------|-----------------------------------------|
| `GET /api/v1/status`           | metrics and hardware state              |
| `WS /api/v1/stream`            | live metrics                            |
| `GET /api/v1/history?range=1h` | history: 10m, 1h, 6h, 24h, 7d, 30d      |
| `GET /api/v1/config`           | settings                                |
| `PATCH /api/v1/config`         | change settings                         |

## License

[MIT](LICENSE)
