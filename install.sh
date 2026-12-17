#!/usr/bin/env bash
set -Eeuo pipefail
missing=()

APP_DIR=/opt/it8297-rgb
SOURCE_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
if [[ $EUID -ne 0 ]]; then
    echo "Run: sudo $0" >&2
    exit 1
fi
for package in python3 python3-venv python3-pip libhidapi-hidraw0 libhidapi-dev; do
    if ! dpkg-query -W -f='${Status}' "$package" 2>/dev/null | grep -q "install ok installed"; then
        missing+=("$package")
    fi
done
if (("${#missing[@]}" > 0)); then
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y "${missing[@]}"
fi
install -d -m 0755 "$APP_DIR"
install -m 0644 "$SOURCE_DIR/it8297-rgb.py" "$APP_DIR/it8297-rgb.py"
python3 -m venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/python" -m pip install --disable-pip-version-check 'hidapi>=0.14,<0.16'
install -m 0644 "$SOURCE_DIR/it8297-rgb.service" /etc/systemd/system/it8297-rgb.service
if [[ ! -e /etc/it8297-rgb.conf ]]; then
    printf 'MODE=off\nCOLOR=8000FF\nSPEED=normal\nBRIGHTNESS=90\n' > /etc/it8297-rgb.conf
    chmod 0644 /etc/it8297-rgb.conf
fi
temporary_bin=$(mktemp)
cat > "$temporary_bin" <<'WRAPPER'
#!/usr/bin/env bash
set -Eeuo pipefail
if [[ $EUID -ne 0 ]]; then
    exec sudo /opt/it8297-rgb/venv/bin/python /opt/it8297-rgb/it8297-rgb.py "$@"
fi
exec /opt/it8297-rgb/venv/bin/python /opt/it8297-rgb/it8297-rgb.py "$@"
WRAPPER
install -o root -g root -m 0755 "$temporary_bin" /usr/local/bin/it8297-rgb
rm -f "$temporary_bin"
systemctl daemon-reload
systemctl enable it8297-rgb.service
systemctl restart it8297-rgb.service
echo "IT8297 RGB installed. Run: it8297-rgb fixed blue"
