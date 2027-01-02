#!/usr/bin/env bash
# Health check for the KDE-on-Hyprland integration points (wallet, portals,
# XDG menu env, autostart, Electron keyring flags, snapshots).
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONF="$HOME/.config/hypr/hyprland.conf"
issues=0
pass() { printf '  [ok]   %s\n' "$1"; }
warn() { printf '  [warn] %s\n' "$1"; issues=$((issues + 1)); }
section() { printf '\n%s\n' "$1"; }

section "Hyprland config"
if [[ -f "$CONF" ]]; then
  pass "hyprland.conf present"
else
  warn "missing $CONF"
fi

if command -v hyprctl >/dev/null 2>&1 && [[ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]]; then
  errs="$(hyprctl configerrors 2>/dev/null | head -n 1)"
  if [[ -z "$errs" ]]; then pass "hyprctl reports no config errors"; else warn "hyprctl configerrors: $errs"; fi
fi

grep -q "pam_kwallet_init" "$CONF" 2>/dev/null \
  && pass "pam_kwallet_init runs at login" \
  || warn "pam_kwallet_init missing from hyprland.conf (wallet won't auto-unlock)"

grep -q "XDG_MENU_PREFIX,plasma-" "$CONF" 2>/dev/null \
  && pass "XDG_MENU_PREFIX=plasma- set (Dolphin/MIME associations)" \
  || warn "XDG_MENU_PREFIX=plasma- missing from hyprland.conf (Dolphin app lookup breaks)"

grep -q "xdg-autostart.py" "$CONF" 2>/dev/null \
  && pass "XDG autostart hook present" \
  || warn "xdg-autostart.py not hooked in hyprland.conf"

if [[ -x "$HOME/.config/hypr/xdg-autostart.py" ]]; then
  pass "xdg-autostart.py executable"
else
  warn "~/.config/hypr/xdg-autostart.py missing or not executable"
fi

section "KDE Wallet / Secret Service"
if pgrep -x ksecretd >/dev/null 2>&1; then
  pass "ksecretd running"
else
  warn "ksecretd not running — run /usr/share/libpam-kwallet-common/pam_kwallet_init or re-login"
fi
if busctl --user list 2>/dev/null | grep -q '^org\.freedesktop\.secrets[[:space:]]'; then
  pass "org.freedesktop.secrets is on the session bus"
else
  warn "org.freedesktop.secrets not available (pam_kwallet_init not run / wallet not unlocked)"
fi
if command -v gdbus >/dev/null 2>&1 && gdbus introspect --session --dest org.freedesktop.portal.Desktop \
  --object-path /org/freedesktop/portal/desktop 2>/dev/null | grep -q "org.freedesktop.portal.Secret"; then
  pass "xdg-desktop-portal exposes the Secret interface"
else
  warn "portal Secret interface missing — check ~/.config/xdg-desktop-portal/portals.conf (org.freedesktop.impl.portal.Secret=kwallet)"
fi

section "Electron / VS Code keyring flags"
if out="$("$SCRIPT_DIR/fix-electron-keyring.sh" --dry-run 2>&1)"; then
  pending="$(printf '%s\n' "$out" | grep '\[would patch\]' || true)"
  if [[ -z "$pending" ]]; then
    pass "all Electron/VS Code launchers use --password-store=kwallet6"
  else
    warn "some launchers are missing --password-store=kwallet6 — run ./fix-electron-keyring.sh"
    printf '%s\n' "$pending" | sed 's/^/         /'
  fi
else
  warn "could not run fix-electron-keyring.sh --dry-run"
fi

section "System tray & network menu"
tray_autoload="$(kreadconfig6 --file kded5rc --group Module-statusnotifierwatcher --key autoload 2>/dev/null || true)"
if [[ "$tray_autoload" == "false" ]]; then
  pass "kded6 statusnotifierwatcher autoload disabled (Waybar owns tray)"
else
  warn "kded6 may steal StatusNotifierWatcher (tray icons vanish) — run: kwriteconfig6 --file kded5rc --group Module-statusnotifierwatcher --key autoload false"
fi
watcher_owner="$(busctl --user list 2>/dev/null | awk '$1 == "org.kde.StatusNotifierWatcher" {print $3; exit}')"
if [[ "$watcher_owner" == "waybar" ]]; then
  pass "StatusNotifierWatcher owned by Waybar"
else
  warn "StatusNotifierWatcher owned by '${watcher_owner:-nobody}' (expected waybar) — restart Waybar after fixing kded5rc"
fi
if [[ -x "$HOME/.config/waybar/network-menu.py" ]]; then
  pass "Waybar network menu installed"
else
  warn "~/.config/waybar/network-menu.py missing or not executable"
fi

section "Snapshots"
if [[ -f "$HOME/.local/share/atelier-espresso-backups/latest-hyprland" ]]; then
  pass "latest snapshot: $(cat "$HOME/.local/share/atelier-espresso-backups/latest-hyprland")"
else
  warn "no Hyprland snapshot yet — run ./backup-hyprland.sh before experiments"
fi

echo
if [[ "$issues" -eq 0 ]]; then
  echo "[doctor] All checks passed."
  exit 0
fi
echo "[doctor] $issues check(s) need attention."
exit 1
