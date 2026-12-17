#!/usr/bin/env python3
"""Native RGB Fusion 2.0 modes for the ITE IT8297 USB HID controller."""

import argparse
import os
import subprocess
import sys

import hid

VID, PID, REPORT_ID = 0x048D, 0x8297, 0xCC
USAGE_PAGE, OTHER_USAGE = 0xFF89, 0x10
CONFIG = "/etc/it8297-rgb.conf"
SERVICE = "it8297-rgb.service"

COLORS = {
    "red": "FF0000", "green": "00FF00", "blue": "0000FF",
    "yellow": "FFFF00", "cyan": "00FFFF", "magenta": "FF00FF",
    "purple": "8000FF", "orange": "FF8000", "pink": "FF69B4",
    "white": "FFFFFF", "warmwhite": "FFD580",
}

CHANNELS = (
    (0x20, 0x01), (0x21, 0x02), (0x22, 0x04), (0x23, 0x08),
    (0x24, 0x10), (0x25, 0x20), (0x26, 0x40), (0x27, 0x80),
)

PULSE_SPEEDS = {
    "slowest": (0x40, 0x06, 0x40, 0x06, 0x20, 0x03),
    "slower": (0x78, 0x05, 0x78, 0x05, 0xBC, 0x02),
    "normal": (0xB0, 0x04, 0xB0, 0x04, 0xF4, 0x01),
    "faster": (0xE8, 0x03, 0xE8, 0x03, 0xF4, 0x01),
    "fastest": (0x84, 0x03, 0x84, 0x03, 0xC2, 0x01),
    "ludicrous": (0x20, 0x03, 0x20, 0x03, 0x90, 0x01),
}
FLASH_SPEEDS = {
    "slowest": (0x64, 0x00, 0x64, 0x00, 0x60, 0x09),
    "slower": (0x64, 0x00, 0x64, 0x00, 0x90, 0x08),
    "normal": (0x64, 0x00, 0x64, 0x00, 0xD0, 0x07),
    "faster": (0x64, 0x00, 0x64, 0x00, 0x08, 0x07),
    "fastest": (0x64, 0x00, 0x64, 0x00, 0x40, 0x06),
    "ludicrous": (0x64, 0x00, 0x64, 0x00, 0x78, 0x05),
}
DOUBLE_FLASH_SPEEDS = {
    "slowest": (0x64, 0x00, 0x64, 0x00, 0x28, 0x0A),
    "slower": (0x64, 0x00, 0x64, 0x00, 0x60, 0x09),
    "normal": (0x64, 0x00, 0x64, 0x00, 0x90, 0x08),
    "faster": (0x64, 0x00, 0x64, 0x00, 0xD0, 0x07),
    "fastest": (0x64, 0x00, 0x64, 0x00, 0x08, 0x07),
    "ludicrous": (0x64, 0x00, 0x64, 0x00, 0x40, 0x06),
}
COLOR_CYCLE_SPEEDS = {
    "slowest": (0x78, 0x05, 0xB0, 0x04, 0x00, 0x00),
    "slower": (0x7E, 0x04, 0x1A, 0x04, 0x00, 0x00),
    "normal": (0x52, 0x03, 0xEE, 0x02, 0x00, 0x00),
    "faster": (0xF8, 0x02, 0x94, 0x02, 0x00, 0x00),
    "fastest": (0x26, 0x02, 0xC2, 0x01, 0x00, 0x00),
    "ludicrous": (0xCC, 0x01, 0x68, 0x01, 0x00, 0x00),
}

MODES = {
    "off": {"value": 0x01, "max_brightness": 0, "color": False},
    "color": {"value": 0x01, "max_brightness": 90, "color": True},
    "pulse": {"value": 0x02, "max_brightness": 90, "color": True,
              "pulses": True, "speeds": PULSE_SPEEDS},
    "flash": {"value": 0x03, "max_brightness": 100, "color": True,
              "pulses": True, "flash_count": 1, "speeds": FLASH_SPEEDS},
    "double-flash": {"value": 0x03, "max_brightness": 100, "color": True,
                     "pulses": True, "flash_count": 2, "speeds": DOUBLE_FLASH_SPEEDS},
    "color-cycle": {"value": 0x04, "max_brightness": 100, "color": False,
                    "cycle_count": 7, "speeds": COLOR_CYCLE_SPEEDS},
}
SPEEDS = ("slowest", "slower", "normal", "faster", "fastest", "ludicrous")


def parse_color(value):
    value = COLORS.get(value.lower(), value.lstrip("#").upper())
    if len(value) != 6 or any(char not in "0123456789ABCDEF" for char in value):
        raise ValueError(f"Unknown color or invalid HEX value: {value}")
    return tuple(bytes.fromhex(value))


def resolve_mode_and_color(mode_or_color, color):
    """Allow a color as the first argument, defaulting to color mode."""
    if mode_or_color in MODES or mode_or_color in ("brightness", "status"):
        return mode_or_color, color
    if color is not None:
        raise ValueError("A color supplied without a mode cannot be followed by another argument")
    return "color", mode_or_color


def read_config():
    values = {"MODE": "off", "COLOR": "8000FF", "SPEED": "normal", "BRIGHTNESS": "90"}
    try:
        with open(CONFIG, encoding="utf-8") as stream:
            for line in stream:
                if "=" in line:
                    key, value = line.strip().split("=", 1)
                    if key in values:
                        values[key] = value
    except FileNotFoundError:
        pass
    values["MODE"] = {"rainbow": "color-cycle", "strobe": "flash", "breathing": "off", "fixed": "color"}.get(values["MODE"], values["MODE"])
    if values["SPEED"] not in SPEEDS:
        values["SPEED"] = "normal"
    return values


def write_config(mode=None, color=None, speed=None, brightness=None):
    values = read_config()
    if mode is not None:
        values["MODE"] = mode
    if color is not None:
        values["COLOR"] = color
    if speed is not None:
        values["SPEED"] = speed
    if brightness is not None:
        values["BRIGHTNESS"] = str(brightness)
    temporary = CONFIG + ".tmp"
    with open(temporary, "w", encoding="utf-8") as stream:
        for key in ("MODE", "COLOR", "SPEED", "BRIGHTNESS"):
            stream.write(f"{key}={values[key]}\n")
    os.chmod(temporary, 0o644)
    os.replace(temporary, CONFIG)


def build_report(channel, mode, color, brightness, speed):
    """Build one 33-byte RGB Fusion 2.0 lighting feature report."""
    settings = MODES[mode]
    if settings["color"]:
        red, green, blue = color
        bgr = (blue, green, red)
    else:
        bgr = (0, 0, 0)

    effective_brightness = min(brightness, settings["max_brightness"])
    speed_values = settings.get("speeds", {}).get(speed, (0, 0, 0, 0, 0, 0))
    data = [
        REPORT_ID, channel[0], channel[1],
        0, 0, 0, 0, 0, 0, 0, 0,
        settings["value"], effective_brightness, 0,
        *bgr,
        0, 0, 0, 0, 0,
        *speed_values,
        0, 0,
        settings.get("cycle_count", 0),
        int(settings.get("pulses", False)),
        settings.get("flash_count", 0),
    ]
    return bytes(data)


def send_feature_report(device, payload):
    report = bytearray(payload)
    report.extend(bytes(64 - len(report)))
    result = device.send_feature_report(bytes(report))
    if result is not None and result < 0:
        raise OSError("Failed to send HID feature report")


def initialize_device(device):
    send_feature_report(device, bytes((REPORT_ID, 0x60)))
    response = device.get_feature_report(REPORT_ID, 64)
    if len(response) < 2 or response[1] != 0x01 or response[0] not in (REPORT_ID, 0):
        raise RuntimeError("Unexpected response while initializing the IT8297 controller")


def apply_settings(device, mode, color, brightness, speed):
    settings = MODES[mode]
    rgb = parse_color(color) if settings["color"] else (0, 0, 0)
    for channel in CHANNELS:
        send_feature_report(device, build_report(channel, mode, rgb, brightness, speed))
    send_feature_report(device, bytes((REPORT_ID, 0x28, 0xFF)))


def apply_config():
    config = read_config()
    mode = config["MODE"]
    if mode not in MODES:
        raise ValueError(f"Unsupported mode in configuration: {mode}")
    brightness = int(config["BRIGHTNESS"])
    if not 0 <= brightness <= 100:
        raise ValueError("Configured brightness must be between 0 and 100")
    speed = config["SPEED"]
    if speed not in SPEEDS:
        raise ValueError(f"Unsupported speed in configuration: {speed}")

    devices = [
        item for item in hid.enumerate(VID, PID)
        if not (item.get("usage_page") == USAGE_PAGE and item.get("usage") == OTHER_USAGE)
    ]
    if not devices:
        raise RuntimeError("ITE IT8297 controller not found (048D:8297)")
    device = hid.device()
    device.open_path(devices[0]["path"])
    try:
        initialize_device(device)
        apply_settings(device, mode, config["COLOR"], brightness, speed)
    finally:
        device.close()
    return mode, min(brightness, MODES[mode]["max_brightness"])


def systemctl(*args, check=True):
    return subprocess.run(["systemctl", *args], check=check).returncode


def restart_service():
    systemctl("restart", SERVICE)


def main():
    parser = argparse.ArgumentParser(description="ITE IT8297 RGB controller")
    parser.add_argument("mode_or_color", nargs="?")
    parser.add_argument("color", nargs="?")
    parser.add_argument("--speed", choices=SPEEDS, default="normal")
    parser.add_argument("--daemon", action="store_true")
    args = parser.parse_args()

    try:
        if args.daemon:
            apply_config()
            return 0
        if not args.mode_or_color:
            parser.print_help()
            print("\nNamed colors: " + ", ".join(COLORS))
            print("Native modes: " + ", ".join(MODES))
            return 0

        mode, color = resolve_mode_and_color(args.mode_or_color, args.color)
        if mode == "status":
            if color:
                raise ValueError("status does not accept an additional argument")
            config = read_config()
            active = subprocess.run(
                ["systemctl", "is-active", SERVICE], capture_output=True, text=True
            ).stdout.strip()
            selected_mode = config["MODE"]
            effective = min(int(config["BRIGHTNESS"]), MODES[selected_mode]["max_brightness"])
            print(
                f"Status: {active}; mode: {selected_mode}; color: #{config['COLOR']}; "
                f"brightness: {effective}% (configured {config['BRIGHTNESS']}%); speed: {config['SPEED']}"
            )
            return 0

        if mode == "brightness":
            if color is None:
                config = read_config()
                print(f"Brightness: {config['BRIGHTNESS']}%")
                return 0
            if not color.isdigit() or not 0 <= int(color) <= 100:
                raise ValueError("Brightness must be an integer between 0 and 100")
            write_config(brightness=int(color))
            restart_service()
            print(f"Brightness configured: {color}%")
            return 0

        settings = MODES[mode]
        if settings["color"]:
            if color is None:
                raise ValueError(f"{mode} requires a color name or HEX value")
            parsed_color = parse_color(color)
            color_hex = "".join(f"{component:02X}" for component in parsed_color)
        else:
            if color is not None:
                raise ValueError(f"{mode} does not accept a color")
            color_hex = "000000"

        config = read_config()
        if settings.get("speeds"):
            speed = args.speed
        else:
            speed = "normal"
        write_config(mode=mode, color=color_hex, speed=speed)
        restart_service()
        effective = min(int(config["BRIGHTNESS"]), settings["max_brightness"])
        print(f"Mode started: {mode}; brightness: {effective}%")
        return 0
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
