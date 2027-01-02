#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HYPR_DIST="$SCRIPT_DIR/dist/hyprland"
BACKUP_ROOT="$HOME/.local/share/atelier-espresso-backups"
TS="$(date +%Y%m%d-%H%M%S)"
BACKUP_DIR="$BACKUP_ROOT/hyprland-$TS"

if [[ ! -d "$HYPR_DIST" ]]; then
  echo "[error] dist/hyprland not found. Run 'python3 build.py --verify' first." >&2
  exit 1
fi

DIRS=(hypr waybar swaync rofi wlogout kitty fastfetch cava btop xdg-desktop-portal)

# 1. Back up any pre-existing configs (KDE Plasma configs are NEVER touched)
mkdir -p "$BACKUP_DIR"
for d in "${DIRS[@]}"; do
  if [[ -d "$HOME/.config/$d" ]]; then
    cp -a "$HOME/.config/$d" "$BACKUP_DIR/"
  fi
done
echo "[backup] Saved any existing Hyprland/shell configs to $BACKUP_DIR"

# 2. Install user-level configs into ~/.config/
for d in "${DIRS[@]}"; do
  mkdir -p "$HOME/.config/$d"
  cp -a "$HYPR_DIST/$d/." "$HOME/.config/$d/"
done
# Expand ~ to explicit $HOME in hyprpaper.conf (hyprpaper 0.8 requires literal path)
sed -i "s|~/.local/share/|$HOME/.local/share/|g" "$HOME/.config/hypr/hyprpaper.conf"
chmod +x "$HOME/.config/waybar/tz-clock.py" "$HOME/.config/hypr/shortcuts.sh" "$HOME/.config/hypr/xdg-autostart.py"
mkdir -p "$HOME/Pictures/Screenshots"

# Guard Ubuntu 26.04 global systemd user units so they NEVER start inside KDE Plasma
for unit in waybar swaync hypridle hyprpaper hyprpolkitagent; do
  dropin="$HOME/.config/systemd/user/${unit}.service.d"
  mkdir -p "$dropin"
  printf "[Unit]\nConditionEnvironment=XDG_CURRENT_DESKTOP=Hyprland\n" > "$dropin/hyprland-only.conf"
done
if command -v systemctl >/dev/null 2>&1; then
  systemctl --user daemon-reload >/dev/null 2>&1 || true
fi

# Ensure fonts & wallpaper exist in ~/.local/share/ (for fresh Home machine installs)
if [[ -d "$SCRIPT_DIR/dist/fonts" ]]; then
  mkdir -p "$HOME/.local/share/fonts/AtelierEspresso"
  cp -a "$SCRIPT_DIR/dist/fonts/"*.ttf "$HOME/.local/share/fonts/AtelierEspresso/"
  command -v fc-cache >/dev/null 2>&1 && fc-cache -f "$HOME/.local/share/fonts" >/dev/null || true
fi
if [[ -d "$SCRIPT_DIR/dist/wallpapers/AtelierEspresso" ]] && [[ ! -d "$HOME/.local/share/wallpapers/AtelierEspresso" ]]; then
  mkdir -p "$HOME/.local/share/wallpapers"
  cp -a "$SCRIPT_DIR/dist/wallpapers/AtelierEspresso" "$HOME/.local/share/wallpapers/"
fi

# 3. Check required apt packages (never invokes sudo silently)
PKGS=(
  hyprland hyprland-qtutils xdg-desktop-portal-hyprland hyprpolkitagent qt6-wayland
  waybar sway-notification-center rofi wlogout
  hyprpaper hyprlock hypridle
  grim slurp wl-clipboard cliphist playerctl brightnessctl pavucontrol network-manager-gnome
  kitty cava fastfetch btop
)
MISSING=()
for pkg in "${PKGS[@]}"; do
  if command -v "$pkg" >/dev/null 2>&1; then
    continue
  fi
  if ! dpkg -s "$pkg" >/dev/null 2>&1; then
    MISSING+=("$pkg")
  fi
done

if [[ ${#MISSING[@]} -gt 0 ]]; then
  echo ""
  echo "[action] Install missing packages once (Ubuntu 26.04 universe):"
  echo "  sudo apt install -y ${MISSING[*]}"
else
  echo "[ok] All Hyprland packages already installed."
  if command -v Hyprland >/dev/null 2>&1; then
    Hyprland --verify-config -c "$HOME/.config/hypr/hyprland.conf" || true
  fi
fi

# Keep Electron/Chromium apps (Brave, VS Code & forks, Obsidian, ...) on KWallet6 under Hyprland
if [[ -x "$SCRIPT_DIR/fix-electron-keyring.sh" ]]; then
  "$SCRIPT_DIR/fix-electron-keyring.sh" || true
fi

# Prevent KDE's kded6 from stealing the StatusNotifierWatcher from Waybar (otherwise tray icons vanish)
if command -v kwriteconfig6 >/dev/null 2>&1; then
  kwriteconfig6 --file kded5rc --group Module-statusnotifierwatcher --key autoload false || true
fi

echo ""
echo "[done] Atelier Espresso Hyprland configs installed to ~/.config/."
echo "[info] KDE Plasma configs were NOT touched. Pick 'Hyprland' or 'Plasma (Wayland)' at login."
