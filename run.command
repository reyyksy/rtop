#!/usr/bin/env sh
# Launcher khusus macOS (bisa langsung diklik dua kali dari Finder atau dijalankan via Terminal)

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
exec "$SCRIPT_DIR/run.sh" "$@"
