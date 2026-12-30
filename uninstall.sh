#!/usr/bin/env bash
set -euo pipefail

BACKUP_ROOT="$HOME/.local/share/atelier-espresso-backups"
BACKUP_DIR="${1:-}"

if [[ -z "$BACKUP_DIR" ]]; then
  if [[ -f "$BACKUP_ROOT/latest" ]]; then
    BACKUP_DIR="$(cat "$BACKUP_ROOT/latest")"
  else
    echo "[error] No backup snapshot found in $BACKUP_ROOT" >&2
    exit 1
  fi
fi

if [[ ! -d "$BACKUP_DIR" ]]; then
  echo "[error] Backup directory does not exist: $BACKUP_DIR" >&2
  exit 1
fi

echo "[rollback] Restoring snapshot: $BACKUP_DIR"

if [[ -d "$BACKUP_DIR/config" ]]; then
  cp -a "$BACKUP_DIR/config/." "$HOME/.config/"
fi

if [[ -d "$BACKUP_DIR/local/konsole" ]]; then
  mkdir -p "$HOME/.local/share/konsole"
  cp -a "$BACKUP_DIR/local/konsole/." "$HOME/.local/share/konsole/"
fi

# Cleanly remove injected GTK overlay file if backup gtk.css no longer references it
for ver in 3.0 4.0; do
  if [[ -f "$HOME/.config/gtk-$ver/gtk.css" ]] && ! grep -qF "atelier-espresso.css" "$HOME/.config/gtk-$ver/gtk.css"; then
    rm -f "$HOME/.config/gtk-$ver/atelier-espresso.css"
  fi
done

# Remove Powerlevel10k override if installed
rm -f "${ZDOTDIR:-$HOME/.config/zsh}/65-atelier-espresso-p10k.zsh"

if [[ -f "$BACKUP_DIR/backup-meta.txt" ]]; then
  prev_cs="$(grep -m1 '^colorscheme=' "$BACKUP_DIR/backup-meta.txt" | cut -d= -f2- || true)"
  prev_pt="$(grep -m1 '^plasmatheme=' "$BACKUP_DIR/backup-meta.txt" | cut -d= -f2- || true)"
  prev_wp="$(grep -m1 '^wallpaper=' "$BACKUP_DIR/backup-meta.txt" | cut -d= -f2- || true)"
  [[ -n "$prev_cs" ]] && command -v plasma-apply-colorscheme >/dev/null 2>&1 && plasma-apply-colorscheme "$prev_cs" >/dev/null || true
  [[ -n "$prev_pt" ]] && command -v plasma-apply-desktoptheme >/dev/null 2>&1 && plasma-apply-desktoptheme "$prev_pt" >/dev/null || true
  if [[ -n "$prev_wp" ]] && command -v plasma-apply-wallpaperimage >/dev/null 2>&1; then
    wp_clean="${prev_wp#file://}"
    [[ -f "$wp_clean" ]] && plasma-apply-wallpaperimage "$wp_clean" >/dev/null || true
  fi
fi

if command -v kbuildsycoca6 >/dev/null 2>&1; then
  kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
fi
if command -v qdbus6 >/dev/null 2>&1; then
  qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
fi

echo "[done] Restored snapshot from $BACKUP_DIR."
