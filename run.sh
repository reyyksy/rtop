#!/usr/bin/env sh
# Launcher rtop untuk Linux, Debian, Ubuntu, Termux (Android), dan macOS

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
APP_FILE="$SCRIPT_DIR/rtop.py"

if command -v python3 >/dev/null 2>&1; then
    exec python3 "$APP_FILE" "$@"
elif command -v python >/dev/null 2>&1; then
    exec python "$APP_FILE" "$@"
else
    echo "[ERROR] Python 3 tidak ditemukan di sistem ini."
    echo "Silakan instal Python terlebih dahulu:"
    echo "  - Debian/Ubuntu : sudo apt update && sudo apt install -y python3"
    echo "  - Termux        : pkg install python"
    echo "  - macOS         : brew install python3"
    exit 1
fi
