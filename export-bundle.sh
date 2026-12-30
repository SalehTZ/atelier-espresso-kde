#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION="$(python3 -c 'import json; print(json.load(open("'"$SCRIPT_DIR"'/tokens.json"))["meta"]["version"])')"
OUT_NAME="atelier-espresso-kde-v${VERSION}.tar.gz"
OUT_PATH="$SCRIPT_DIR/$OUT_NAME"

if [[ ! -d "$SCRIPT_DIR/dist" ]]; then
  echo "[error] dist/ missing. Run 'python3 build.py --verify' first." >&2
  exit 1
fi

tar -czf "$OUT_PATH" \
  -C "$SCRIPT_DIR" \
  --transform='s,^,atelier-espresso-kde/,' \
  dist \
  docs/cheatsheet \
  install.sh \
  install-hyprland.sh \
  backup-hyprland.sh \
  restore-hyprland.sh \
  fix-electron-keyring.sh \
  hyprland-doctor.sh \
  uninstall.sh \
  tokens.json \
  build.py \
  hyprland_gen.py \
  vendor \
  LICENSE \
  README.md

echo "[bundle] Created $OUT_PATH ($(du -h "$OUT_PATH" | cut -f1))"
