#!/usr/bin/env bash
set -Eeuo pipefail
missing=()

APP_DIR=/opt/rgb-it8297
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
install -m 0644 "$SOURCE_DIR/rgb-it8297.py" "$APP_DIR/rgb-it8297.py"
python3 -m venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/python" -m pip install --disable-pip-version-check 'hidapi>=0.14,<0.16'
install -m 0644 "$SOURCE_DIR/rgb-it8297.service" /etc/systemd/system/rgb-it8297.service
if [[ ! -e /etc/rgb-it8297.conf ]]; then
    printf 'MODE=off\nCOLOR=8000FF\nSPEED=normal\nBRIGHTNESS=90\n' > /etc/rgb-it8297.conf
    chmod 0644 /etc/rgb-it8297.conf
fi
temporary_bin=$(mktemp)
cat > "$temporary_bin" <<'WRAPPER'
#!/usr/bin/env bash
set -Eeuo pipefail
if [[ $EUID -ne 0 ]]; then
    exec sudo /opt/rgb-it8297/venv/bin/python /opt/rgb-it8297/rgb-it8297.py "$@"
fi
exec /opt/rgb-it8297/venv/bin/python /opt/rgb-it8297/rgb-it8297.py "$@"
WRAPPER
install -o root -g root -m 0755 "$temporary_bin" /usr/local/bin/rgb-it8297
rm -f "$temporary_bin"
systemctl daemon-reload
systemctl enable rgb-it8297.service
systemctl restart rgb-it8297.service
echo "IT8297 RGB installed. Run: rgb-it8297 color blue"
