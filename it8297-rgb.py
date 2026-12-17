#!/usr/bin/env python3
"""Persistent software effects for the ITE IT8297 USB HID controller."""

import argparse
import colorsys
import math
import os
import subprocess
import sys
import time

import hid

VID, PID, REPORT_ID = 0x048D, 0x8297, 0xCC
CONFIG = "/etc/it8297-rgb.conf"
SERVICE = "it8297-rgb.service"
COLORS = {
    "red": "FF0000", "green": "00FF00", "blue": "0000FF",
    "yellow": "FFFF00", "cyan": "00FFFF", "magenta": "FF00FF",
    "purple": "8000FF", "orange": "FF8000", "pink": "FF69B4",
    "white": "FFFFFF", "warmwhite": "FFD580", "off": "000000",
}
PALETTE = ("red", "orange", "yellow", "green", "cyan", "blue", "purple", "magenta")
MODES = ("rainbow", "breathing", "pulse", "strobe")


def parse_color(value):
    value = COLORS.get(value.lower(), value.lstrip("#").upper())
    if len(value) != 6 or any(c not in "0123456789ABCDEF" for c in value):
        raise ValueError(f"Unknown color or invalid HEX value: {value}")
    return tuple(bytes.fromhex(value))


def set_color(red, green, blue):
    devices = hid.enumerate(VID, PID)
    if not devices:
        raise RuntimeError("ITE IT8297 controller not found (048D:8297)")
    device = hid.device()
    device.open_path(devices[0]["path"])
    try:
        def send(payload):
            report = bytearray(payload[:64])
            report.extend([0] * (64 - len(report)))
            if device.send_feature_report(report) < 0:
                raise OSError("Failed to send HID report")

        send([REPORT_ID, 0x33, 2, 0, 1, 0, 2, 0, 1, 0, 0, 1, 2, 0, 0, 1, 2, 0])
        send([REPORT_ID, 0x31, 0])
        for header in (0x20, 0x21, 0x23, 0x24):
            packet = bytearray(64)
            packet[0:2] = bytes((REPORT_ID, header))
            packet[2:6] = (1 << (header - 0x20)).to_bytes(4, "little")
            packet[11:14] = bytes((1, 100, 0))
            packet[14:18] = bytes((blue, green, red, 0))
            packet[22:30] = (1200).to_bytes(2, "little") * 2 + (200).to_bytes(2, "little") * 2
            send(packet)
            send([REPORT_ID, 0x28, 0xFF])
            time.sleep(0.05)
    finally:
        device.close()


def read_config():
    values = {"MODE": "off", "COLOR": "8000FF", "SPEED": "0.08"}
    try:
        with open(CONFIG, encoding="utf-8") as stream:
            for line in stream:
                if "=" in line:
                    key, value = line.strip().split("=", 1)
                    if key in values:
                        values[key] = value
    except FileNotFoundError:
        pass
    return values


def write_config(mode, color="8000FF", speed=0.08):
    temporary = CONFIG + ".tmp"
    with open(temporary, "w", encoding="utf-8") as stream:
        stream.write(f"MODE={mode}\nCOLOR={color}\nSPEED={speed}\n")
    os.chmod(temporary, 0o644)
    os.replace(temporary, CONFIG)


def systemctl(*args, check=True):
    return subprocess.run(["systemctl", *args], check=check).returncode


def daemon():
    frame = 0
    while True:
        config = read_config()
        mode = config["MODE"]
        if mode not in MODES:
            return 0
        color = parse_color(config["COLOR"])
        speed = float(config["SPEED"])
        if mode == "rainbow":
            rgb = tuple(round(v * 255) for v in colorsys.hsv_to_rgb(((frame * 12) % 360) / 360, 1, 1))
        elif mode == "breathing":
            brightness = (1 - math.cos(2 * math.pi * frame / 120)) / 2
            rgb = tuple(round(v * brightness) for v in color)
        elif mode == "pulse":
            brightness = 0.08 + 0.92 * ((1 - math.cos(2 * math.pi * frame / 60)) / 2)
            rgb = tuple(round(v * brightness) for v in color)
        elif mode == "strobe":
            set_color(255, 255, 255)
            time.sleep(0.04)
            set_color(0, 0, 0)
            time.sleep(0.12)
            frame += 1
            continue
        set_color(*rgb)
        frame += 1
        time.sleep(speed)


def main():
    parser = argparse.ArgumentParser(description="ITE IT8297 RGB controller")
    parser.add_argument("mode", nargs="?")
    parser.add_argument("color", nargs="?")
    parser.add_argument("--speed", type=float, default=0.08)
    parser.add_argument("--daemon", action="store_true")
    args = parser.parse_args()
    try:
        if args.daemon:
            return daemon()
        if not args.mode:
            parser.print_help()
            print("\nColors: " + ", ".join(COLORS))
            print("Effects: " + ", ".join(MODES))
            return 0
        mode = args.mode.lower()
        if mode == "status":
            config = read_config()
            active = subprocess.run(["systemctl", "is-active", SERVICE], capture_output=True, text=True).stdout.strip()
            print(f"Status: {active}; mode: {config['MODE']}; color: #{config['COLOR']}; speed: {config['SPEED']} s")
            return 0
        if mode == "stop":
            write_config("off")
            systemctl("stop", SERVICE, check=False)
            print("Effect stopped.")
            return 0
        if mode in MODES:
            if args.speed < 0.02 or args.speed > 2:
                raise ValueError("Speed must be between 0.02 and 2 seconds")
            if mode in ("rainbow", "strobe") and args.color:
                raise ValueError(f"{mode} does not accept a color")
            color = parse_color(args.color or "purple")
            write_config(mode, "".join(f"{v:02X}" for v in color), args.speed)
            systemctl("restart", SERVICE)
            print(f"Effect started: {mode}")
            return 0
        if args.color:
            raise ValueError("Static color mode accepts only one argument")
        rgb = parse_color(mode)
        write_config("off")
        systemctl("stop", SERVICE, check=False)
        set_color(*rgb)
        print("Color applied: #" + "".join(f"{v:02X}" for v in rgb))
        return 0
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
