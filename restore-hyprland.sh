#!/usr/bin/env bash
# Restore a Hyprland/shell snapshot created by backup-hyprland.sh.
set -euo pipefail

BACKUP_ROOT="$HOME/.local/share/atelier-espresso-backups"
SNAP="${1:-}"

if [[ -z "$SNAP" ]]; then
  if [[ -f "$BACKUP_ROOT/latest-hyprland" ]]; then
    SNAP="$(cat "$BACKUP_ROOT/latest-hyprland")"
  else
    echo "[error] No Hyprland snapshot known. Run backup-hyprland.sh first." >&2
    exit 1
  fi
fi

# Allow passing just the snapshot suffix/name: restore-hyprland.sh before-aylur
if [[ ! -d "$SNAP" && -d "$BACKUP_ROOT/$SNAP" ]]; then
  SNAP="$BACKUP_ROOT/$SNAP"
fi
if [[ ! -d "$SNAP" ]]; then
  match="$(ls -dt "$BACKUP_ROOT"/hyprland-"$SNAP"-* 2>/dev/null | head -n 1 || true)"
  [[ -n "$match" ]] && SNAP="$match"
fi
if [[ ! -d "$SNAP/config/hypr" ]]; then
  echo "[error] Not a valid Hyprland snapshot: $SNAP" >&2
  exit 1
fi

DIRS=(hypr waybar swaync rofi wlogout kitty fastfetch cava btop xdg-desktop-portal)
for d in "${DIRS[@]}"; do
  if [[ -d "$SNAP/config/$d" ]]; then
    rm -rf "$HOME/.config/$d"
    cp -a "$SNAP/config/$d" "$HOME/.config/$d"
  fi
done

# Stop leftover shells from a test theme, if they are running.
pkill -x ags 2>/dev/null || true
pkill -x eww 2>/dev/null || true

if [[ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]] && command -v hyprctl >/dev/null 2>&1; then
  hyprctl reload >/dev/null 2>&1 || true
fi
if command -v systemctl >/dev/null 2>&1; then
  systemctl --user restart xdg-desktop-portal.service >/dev/null 2>&1 || true
fi

echo "[ok] Restored Hyprland/shell configs from: $SNAP"
echo "     Re-login if a test shell (ags/eww) is still running; remove ~/.config/ags or ~/.config/eww if you added them."
