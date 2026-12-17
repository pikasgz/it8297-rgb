# IT8297 RGB

A lightweight Linux command-line tool for controlling RGB lighting through the ITE IT8297 USB HID controller (USB ID `048D:8297`).

The project applies static colors and runs persistent software lighting effects through a systemd service. It was tested on a Gigabyte X570 AORUS ULTRA. Other boards using the same controller may work, but have not been verified.

## Features

- Set a named color or a custom HEX color using six hexadecimal digits (`RRGGBB`), with or without a leading `#`.
- Run rainbow, breathing, pulse, and strobe effects.
- Keep effects running after the terminal closes and across reboots.
- Inspect the current service and effect status.
- Install and uninstall with the included shell scripts.

## Requirements

- Linux with systemd and APT.
- Python 3, `venv`, and pip.
- ITE IT8297 controller exposed as USB HID device `048D:8297`.
- Root privileges for installation and hardware access.

The installer installs the required system packages and creates an isolated Python virtual environment. Python dependency: `hidapi >=0.14,<0.16`.

## Installation

Clone the repository, enter its directory, and run:

```bash
git clone https://github.com/pikasgz/it8297-rgb.git
cd it8297-rgb
sudo ./install.sh
```

The installer places the application in `/opt/it8297-rgb`, installs the `it8297-rgb` command in `/usr/local/bin`, creates the systemd service, and enables it at startup.

## Usage

```bash
it8297-rgb blue
it8297-rgb '#FF8000'
it8297-rgb FF8000
it8297-rgb rainbow
it8297-rgb breathing cyan
it8297-rgb pulse purple
it8297-rgb strobe
it8297-rgb off
it8297-rgb status
it8297-rgb stop
```

Available named colors:

`red`, `green`, `blue`, `yellow`, `cyan`, `magenta`, `purple`, `orange`, `pink`, `white`, `warmwhite`, and `off`.

Available effects:

- `rainbow`: continuously cycles through the color spectrum.
- `breathing <color>`: smoothly fades the selected color in and out.
- `pulse <color>`: pulses the selected color without fully switching it off.
- `strobe`: alternates white for 40 ms and off for 120 ms. Actual flash frequency is lower because each HID update takes additional time.

The `--speed` option (0.02–2 seconds) adjusts the update interval for rainbow, breathing, and pulse:

```bash
it8297-rgb rainbow --speed 0.04
it8297-rgb breathing cyan --speed 0.12
```

Static colors stop any running effect and are applied immediately. Effects run in the background through `it8297-rgb.service`. Switching effects restarts the same service.

## Configuration and service

Persistent settings are stored in `/etc/it8297-rgb.conf`:

```ini
MODE=off
COLOR=8000FF
SPEED=0.08
```

Useful systemd commands:

```bash
systemctl status it8297-rgb.service
journalctl -u it8297-rgb.service -f
sudo systemctl restart it8297-rgb.service
```

## Uninstallation

Run the included uninstaller:

```bash
sudo ./uninstall.sh
```

It stops and disables the service, then removes the application, command wrapper, and local configuration. System packages installed as dependencies are left untouched.

## Notes

- The controller must be visible to the operating system as USB HID device `048D:8297`.
- Lighting effects are generated in software by sending successive HID feature reports.
- Hardware compatibility beyond the tested Gigabyte X570 AORUS ULTRA has not been confirmed.
