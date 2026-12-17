#!/usr/bin/env bash
set -Eeuo pipefail

APP_DIR=/opt/it8297-rgb
SERVICE=it8297-rgb.service

if [[ $EUID -ne 0 ]]; then
    echo "Run: sudo $0" >&2
    exit 1
fi

systemctl disable --now "$SERVICE" 2>/dev/null || true
rm -f "/etc/systemd/system/$SERVICE"
rm -f /usr/local/bin/it8297-rgb
rm -f /etc/it8297-rgb.conf
rm -rf -- "$APP_DIR"
systemctl daemon-reload
systemctl reset-failed "$SERVICE" 2>/dev/null || true

echo "IT8297 RGB uninstalled."
