#!/usr/bin/env bash
# Snapshot the Atelier Espresso Hyprland/shell configs before testing another theme.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_ROOT="$HOME/.local/share/atelier-espresso-backups"
NAME="${1:-snapshot}"
TS="$(date +%Y%m%d-%H%M%S)"
DEST="$BACKUP_ROOT/hyprland-${NAME}-${TS}"
DIRS=(hypr waybar swaync rofi wlogout kitty fastfetch cava btop xdg-desktop-portal)

mkdir -p "$DEST/config"
for d in "${DIRS[@]}"; do
  if [[ -d "$HOME/.config/$d" ]]; then
    cp -a "$HOME/.config/$d" "$DEST/config/"
  fi
done

if [[ ! -d "$DEST/config/hypr" ]]; then
  echo "[error] No ~/.config/hypr found — nothing to snapshot." >&2
  exit 1
fi

# Keep a package list alongside the configs so you can see what a test theme added.
if command -v dpkg >/dev/null 2>&1; then
  dpkg --get-selections > "$DEST/dpkg-selections.txt" 2>/dev/null || true
fi

printf '%s\n' "$DEST" > "$BACKUP_ROOT/latest-hyprland"

echo "[ok] Snapshot saved: $DEST"
echo "     Restore with: $SCRIPT_DIR/restore-hyprland.sh"
