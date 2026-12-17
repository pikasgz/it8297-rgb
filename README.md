# IT8297 RGB

A Linux command-line tool for controlling RGB lighting through the ITE IT8297 USB HID controller (USB ID `048D:8297`).

The controller uses native RGB Fusion 2.0 lighting modes. Effects are configured once in the hardware rather than animated by repeated software color updates. The project was tested on a Gigabyte X570 AORUS ULTRA; other boards using the same controller have not been verified.

## Native modes

Only the six documented hardware modes are exposed:

| Mode | Color | Description |
| --- | --- | --- |
| `off` | No | Turns lighting off. |
| `fixed` | Required | Displays one static color. |
| `pulse` | Required | Hardware-driven pulse effect. |
| `flash` | Required | Hardware-driven single flash. |
| `double-flash` | Required | Hardware-driven double flash. |
| `color-cycle` | No | Hardware-driven rainbow color cycle. |

There is no software-generated breathing, strobe, or other additional effect.

## Requirements

- Linux with systemd and APT.
- Python 3, `venv`, and pip.
- ITE IT8297 controller exposed as USB HID device `048D:8297`.
- Root privileges for installation and hardware access.

The installer creates an isolated Python virtual environment and installs `hidapi >=0.14,<0.16`.

## Installation

```bash
git clone https://github.com/pikasgz/it8297-rgb.git
cd it8297-rgb
sudo ./install.sh
```

The installer places the application in `/opt/it8297-rgb`, installs the `it8297-rgb` command in `/usr/local/bin`, creates the systemd service, and enables it at startup.

## Usage

```bash
it8297-rgb fixed blue
it8297-rgb fixed '#FF8000'
it8297-rgb pulse purple
it8297-rgb flash red --speed faster
it8297-rgb double-flash cyan
it8297-rgb color-cycle --speed normal
it8297-rgb off
it8297-rgb brightness 75
it8297-rgb brightness
it8297-rgb status
```

Named colors: `red`, `green`, `blue`, `yellow`, `cyan`, `magenta`, `purple`, `orange`, `pink`, `white`, and `warmwhite`.

Custom colors accept six hexadecimal digits (`RRGGBB`), with or without a leading `#`.

### Speed

Native speed is selected from six hardware profiles:

`slowest`, `slower`, `normal`, `faster`, `fastest`, `ludicrous`.

Speed applies to `pulse`, `flash`, `double-flash`, and `color-cycle`. The default is `normal`.

### Brightness

Set the configured brightness from 0 to 100:

```bash
it8297-rgb brightness 50
it8297-rgb brightness 100
```

The hardware protocol documents maximum brightness values of 90 for `fixed` and `pulse`, and 100 for `flash`, `double-flash`, and `color-cycle`. The requested value is clamped to the active mode's maximum. `off` always uses zero.

Brightness is a hardware setting, not an RGB software multiplier. The value shown by the CLI is the configured/effective value; the controller does not provide a brightness readback in this protocol.

## Configuration and service

Settings are stored in `/etc/it8297-rgb.conf` and reapplied by `it8297-rgb.service` at boot. Changing a mode or brightness restarts the service so the controller receives the new native configuration.

Useful systemd commands:

```bash
systemctl status it8297-rgb.service
journalctl -u it8297-rgb.service
sudo systemctl restart it8297-rgb.service
```

## Uninstallation

```bash
sudo ./uninstall.sh
```

The uninstaller stops and disables the service, then removes the application, command wrapper, and local configuration. System packages installed as dependencies are left untouched.

## Notes

- The implementation follows the documented RGB Fusion 2.0 protocol used by liquidctl for the ITE 8297.
- The six modes are native hardware modes; the application does not continuously rewrite LED colors to animate them.
- Hardware behavior, brightness levels, and speed profiles should be verified on the target motherboard after installation.
- Hardware compatibility beyond the tested Gigabyte X570 AORUS ULTRA has not been confirmed.
