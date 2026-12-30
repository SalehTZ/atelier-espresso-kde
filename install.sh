#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIST_DIR="$SCRIPT_DIR/dist"
THEME_ID="AtelierEspresso"
ICON_THEME="AtelierEspresso-Icons"
THEME_NAME="Atelier Espresso"
BACKUP_ROOT="$HOME/.local/share/atelier-espresso-backups"

DO_APPLY=1
INSTALL_WALLPAPER=1
INSTALL_FONTS=1
INSTALL_APPS=1

for arg in "$@"; do
  case "$arg" in
    --apply) DO_APPLY=1 ;;
    --install-only) DO_APPLY=0 ;;
    --no-wallpaper) INSTALL_WALLPAPER=0 ;;
    --no-fonts) INSTALL_FONTS=0 ;;
    --no-apps) INSTALL_APPS=0 ;;
    -h|--help)
      echo "Usage: ./install.sh [--apply | --install-only] [--no-wallpaper] [--no-fonts] [--no-apps]"
      exit 0
      ;;
    *)
      echo "[error] Unknown flag: $arg" >&2
      exit 1
      ;;
  esac
done

if [[ ! -d "$DIST_DIR" ]]; then
  echo "[error] dist/ directory not found. Run 'python3 build.py' first." >&2
  exit 1
fi

backup_current_state() {
  local ts backup_dir
  ts="$(date +%Y%m%d-%H%M%S)"
  backup_dir="$BACKUP_ROOT/$ts"
  mkdir -p "$backup_dir/config" "$backup_dir/local/konsole"

  local config_files=(
    "kdeglobals"
    "kwinrc"
    "plasmarc"
    "kcminputrc"
    "konsolerc"
    "Kvantum/kvantum.kvconfig"
    "gtk-3.0/settings.ini"
    "gtk-3.0/gtk.css"
    "gtk-4.0/settings.ini"
    "gtk-4.0/gtk.css"
    "Code/User/settings.json"
    "zed/settings.json"
  )
  for rel in "${config_files[@]}"; do
    if [[ -f "$HOME/.config/$rel" ]]; then
      mkdir -p "$backup_dir/config/$(dirname "$rel")"
      cp -a "$HOME/.config/$rel" "$backup_dir/config/$rel"
    fi
  done

  if [[ -d "$HOME/.local/share/konsole" ]]; then
    for prof in "$HOME/.local/share/konsole/"*.profile; do
      if [[ -f "$prof" ]]; then
        cp -a "$prof" "$backup_dir/local/konsole/"
      fi
    done
  fi

  {
    echo "timestamp=$ts"
    echo "colorscheme=$(kreadconfig6 --file kdeglobals --group General --key ColorScheme 2>/dev/null || true)"
    echo "widgetstyle=$(kreadconfig6 --file kdeglobals --group KDE --key widgetStyle 2>/dev/null || true)"
    echo "lookandfeel=$(kreadconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage 2>/dev/null || true)"
    echo "icons=$(kreadconfig6 --file kdeglobals --group Icons --key Theme 2>/dev/null || true)"
    echo "plasmatheme=$(kreadconfig6 --file plasmarc --group Theme --key name 2>/dev/null || true)"
    echo "kwin_lib=$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key library 2>/dev/null || true)"
    echo "kwin_theme=$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme 2>/dev/null || true)"
    echo "wallpaper=$(grep -m1 '^Image=' "$HOME/.config/plasma-org.kde.plasma.desktop-appletsrc" 2>/dev/null | cut -d= -f2- || true)"
  } > "$backup_dir/backup-meta.txt"

  echo "$backup_dir" > "$BACKUP_ROOT/latest"
  echo "[backup] Saved current config snapshot to $backup_dir"
}

install_files() {
  echo "[install] Installing $THEME_NAME components into user directories (no sudo)..."

  mkdir -p \
    "$HOME/.local/share/color-schemes" \
    "$HOME/.local/share/plasma/desktoptheme" \
    "$HOME/.config/Kvantum" \
    "$HOME/.local/share/aurorae/themes" \
    "$HOME/.local/share/plasma/look-and-feel" \
    "$HOME/.local/share/icons" \
    "$HOME/.local/share/konsole" \
    "$HOME/.local/share/wallpapers" \
    "$HOME/.config/gtk-3.0" \
    "$HOME/.config/gtk-4.0"

  cp -a "$DIST_DIR/color-schemes/$THEME_ID.colors" "$HOME/.local/share/color-schemes/"

  rm -rf "$HOME/.local/share/plasma/desktoptheme/$THEME_ID"
  cp -a "$DIST_DIR/plasma/desktoptheme/$THEME_ID" "$HOME/.local/share/plasma/desktoptheme/"

  rm -rf "$HOME/.config/Kvantum/$THEME_ID"
  cp -a "$DIST_DIR/kvantum/$THEME_ID" "$HOME/.config/Kvantum/"

  rm -rf "$HOME/.local/share/aurorae/themes/$THEME_ID"
  cp -a "$DIST_DIR/aurorae/$THEME_ID" "$HOME/.local/share/aurorae/themes/"

  rm -rf "$HOME/.local/share/plasma/look-and-feel/$THEME_ID"
  cp -a "$DIST_DIR/look-and-feel/$THEME_ID" "$HOME/.local/share/plasma/look-and-feel/"

  rm -rf "$HOME/.local/share/icons/$ICON_THEME"
  cp -a "$DIST_DIR/icons/$ICON_THEME" "$HOME/.local/share/icons/"

  cp -a "$DIST_DIR/konsole/$THEME_ID.colorscheme" "$HOME/.local/share/konsole/"

  if [[ "$INSTALL_WALLPAPER" -eq 1 ]]; then
    rm -rf "$HOME/.local/share/wallpapers/$THEME_ID"
    cp -a "$DIST_DIR/wallpapers/$THEME_ID" "$HOME/.local/share/wallpapers/"
  fi

  cp -a "$DIST_DIR/gtk/atelier-espresso.css" "$HOME/.config/gtk-3.0/atelier-espresso.css"
  cp -a "$DIST_DIR/gtk/atelier-espresso.css" "$HOME/.config/gtk-4.0/atelier-espresso.css"

  if [[ "$INSTALL_FONTS" -eq 1 ]] && [[ -d "$DIST_DIR/fonts" ]]; then
    mkdir -p "$HOME/.local/share/fonts/$THEME_ID"
    cp -a "$DIST_DIR/fonts/"*.ttf "$HOME/.local/share/fonts/$THEME_ID/"
    if command -v fc-cache >/dev/null 2>&1; then
      fc-cache -f "$HOME/.local/share/fonts" >/dev/null
    fi
  fi

  if [[ "$INSTALL_APPS" -eq 1 ]] && [[ -d "$DIST_DIR/apps" ]]; then
    # VS Code local extension (works offline, no marketplace required)
    if [[ -d "$HOME/.vscode" ]] || command -v code >/dev/null 2>&1; then
      local vsc_ext="$HOME/.vscode/extensions/atelier-espresso.atelier-espresso-theme-1.0.0"
      mkdir -p "$HOME/.vscode/extensions"
      rm -rf "$vsc_ext"
      cp -a "$DIST_DIR/apps/vscode/atelier-espresso-theme" "$vsc_ext"
    fi
    # Zed theme JSON
    if [[ -d "$HOME/.config/zed" ]] || command -v zed >/dev/null 2>&1; then
      mkdir -p "$HOME/.config/zed/themes"
      cp -a "$DIST_DIR/apps/zed/atelier-espresso.json" "$HOME/.config/zed/themes/"
    fi
  fi
}

apply_app_themes() {
  if [[ "$INSTALL_APPS" -ne 1 ]]; then
    return 0
  fi

  # VS Code settings.json (non-destructive regex update preserving comments & trailing commas)
  local vsc_settings="$HOME/.config/Code/User/settings.json"
  if [[ -f "$vsc_settings" ]]; then
    python3 - "$vsc_settings" "$THEME_NAME" <<'PY'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
theme = sys.argv[2]
txt = p.read_text(encoding="utf-8")
if re.search(r'"workbench\.colorTheme"\s*:', txt):
    new = re.sub(r'("workbench\.colorTheme"\s*:\s*)"[^"]*"', rf'\1"{theme}"', txt, count=1)
else:
    idx = txt.rfind("}")
    new = txt[:idx] + f'  "workbench.colorTheme": "{theme}",\n' + txt[idx:]
p.write_text(new, encoding="utf-8")
PY
    echo "[apps] VS Code theme set to '$THEME_NAME'"
  fi

  # Zed settings.json (preserves light theme, mode, proxy, fonts, and context_servers)
  local zed_settings="$HOME/.config/zed/settings.json"
  if [[ -f "$zed_settings" ]]; then
    python3 - "$zed_settings" "$THEME_NAME" <<'PY'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
theme = sys.argv[2]
txt = p.read_text(encoding="utf-8")
if re.search(r'"dark"\s*:', txt):
    new = re.sub(r'("dark"\s*:\s*)"[^"]*"', rf'\1"{theme}"', txt, count=1)
    p.write_text(new, encoding="utf-8")
PY
    echo "[apps] Zed dark theme set to '$THEME_NAME'"
  fi

  # Powerlevel10k zsh truecolor override (drops modular file in $ZDOTDIR when auto-sourced)
  local zdot="${ZDOTDIR:-$HOME/.config/zsh}"
  if [[ -f "$HOME/.p10k.zsh" ]] && [[ -f "$zdot/.zshrc" ]] && grep -qE '\*\.zsh' "$zdot/.zshrc"; then
    cp -a "$DIST_DIR/apps/zsh/atelier-espresso-p10k.zsh" "$zdot/65-atelier-espresso-p10k.zsh"
    echo "[apps] Powerlevel10k override installed to $zdot/65-atelier-espresso-p10k.zsh"
  elif [[ -f "$HOME/.p10k.zsh" ]]; then
    echo "[tip] Source Powerlevel10k theme after ~/.p10k.zsh: source $DIST_DIR/apps/zsh/atelier-espresso-p10k.zsh"
  fi
}

update_gtk_css() {
  local css_file="$1"
  local import_line="@import 'atelier-espresso.css';"
  if [[ ! -f "$css_file" ]]; then
    printf "@import 'colors.css';\n%s\n" "$import_line" > "$css_file"
  elif ! grep -qF "atelier-espresso.css" "$css_file"; then
    printf "\n%s\n" "$import_line" >> "$css_file"
  fi
}

update_gtk_ini() {
  local ini_file="$1"
  if [[ ! -f "$ini_file" ]]; then
    return 0
  fi
  python3 - "$ini_file" <<'PY'
import sys, pathlib
p = pathlib.Path(sys.argv[1])
txt = p.read_text(encoding="utf-8")
updates = {
    "gtk-application-prefer-dark-theme": "true",
    "gtk-icon-theme-name": "AtelierEspresso-Icons",
    "gtk-font-name": "Plus Jakarta Sans,  10",
}
lines = txt.splitlines()
seen = set()
out = []
for line in lines:
    if "=" in line and not line.lstrip().startswith("["):
        k = line.split("=", 1)[0].strip()
        if k in updates:
            out.append(f"{k}={updates[k]}")
            seen.add(k)
            continue
    out.append(line)
for k, v in updates.items():
    if k not in seen:
        out.append(f"{k}={v}")
p.write_text("\n".join(out) + "\n", encoding="utf-8")
PY
}

update_konsole_profile() {
  local def_prof prof_path
  def_prof="$(kreadconfig6 --file konsolerc --group "Desktop Entry" --key DefaultProfile 2>/dev/null || true)"
  if [[ -z "$def_prof" ]]; then
    return 0
  fi
  prof_path="$HOME/.local/share/konsole/$def_prof"
  if [[ -f "$prof_path" ]]; then
    kwriteconfig6 --file "$prof_path" --group Appearance --key ColorScheme "$THEME_ID"
    if fc-list : family 2>/dev/null | grep -qFi "JetBrainsMono Nerd Font" || [[ "$(fc-match -f '%{family}' 'JetBrainsMono Nerd Font' 2>/dev/null)" == *"JetBrainsMono"* ]]; then
      kwriteconfig6 --file "$prof_path" --group Appearance --key Font "JetBrainsMono Nerd Font,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1"
    fi
  fi
}

apply_live() {
  echo "[apply] Applying $THEME_NAME live (preserving kzones, titlebar buttons, and panel applets)..."

  # Fonts check (avoid SIGPIPE under set -o pipefail)
  local ui_font="Plus Jakarta Sans"
  local mono_font="JetBrainsMono Nerd Font"
  if ! fc-list : family 2>/dev/null | grep -qFi "$mono_font" && [[ "$(fc-match -f '%{family}' "$mono_font" 2>/dev/null)" != *"JetBrainsMono"* ]]; then
    echo "[warn] '$mono_font' not found on this machine. Keeping current monospace font."
    mono_font=""
  fi

  # Color scheme & Plasma Desktop Style
  if command -v plasma-apply-colorscheme >/dev/null 2>&1; then
    plasma-apply-colorscheme "$THEME_ID" >/dev/null
  else
    kwriteconfig6 --file kdeglobals --group General --key ColorScheme "$THEME_ID"
  fi

  if command -v plasma-apply-desktoptheme >/dev/null 2>&1; then
    plasma-apply-desktoptheme "$THEME_ID" >/dev/null
  else
    kwriteconfig6 --file plasmarc --group Theme --key name "$THEME_ID"
  fi

  # Kvantum Qt6 style
  if command -v kvantummanager >/dev/null 2>&1; then
    kvantummanager --set "$THEME_ID" >/dev/null
    kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle "kvantum-dark"
  else
    echo "[warn] kvantummanager not found. Install with: sudo apt install qt6-style-kvantum"
  fi

  # LookAndFeel metadata pointer (do NOT run plasma-apply-lookandfeel --apply-layout so panel stays untouched)
  kwriteconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage "$THEME_ID"

  # Icon overlay
  kwriteconfig6 --file kdeglobals --group Icons --key Theme "$ICON_THEME"

  # Typography
  if [[ "$INSTALL_FONTS" -eq 1 ]]; then
    kwriteconfig6 --file kdeglobals --group General --key font "$ui_font,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1"
    kwriteconfig6 --file kdeglobals --group General --key menuFont "$ui_font,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1"
    kwriteconfig6 --file kdeglobals --group General --key toolBarFont "$ui_font,9,-1,5,400,0,0,0,0,0,0,0,0,0,0,1"
    kwriteconfig6 --file kdeglobals --group General --key smallestReadableFont "$ui_font,8,-1,5,400,0,0,0,0,0,0,0,0,0,0,1"
    kwriteconfig6 --file kdeglobals --group WM --key activeFont "$ui_font,10,-1,5,500,0,0,0,0,0,0,0,0,0,0,1"
    if [[ -n "$mono_font" ]]; then
      kwriteconfig6 --file kdeglobals --group General --key fixed "$mono_font,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1"
    fi
  fi

  # Aurorae v2 window decoration (preserves ButtonsOnLeft / ButtonsOnRight / kzones / kinetic effects!)
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "org.kde.kwin.aurorae.v2"
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme "__aurorae__svg__${THEME_ID}"
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize Normal
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSizeAuto false

  # Smoked Espresso Glass blur tuning
  kwriteconfig6 --file kwinrc --group Plugins --key blurEnabled true
  kwriteconfig6 --file kwinrc --group Effect-blur --key BlurStrength 10
  kwriteconfig6 --file kwinrc --group Effect-blur --key NoiseStrength 3

  # Subtle Dim Inactive so the active window pops unmistakably
  kwriteconfig6 --file kwinrc --group Plugins --key diminactiveEnabled true
  kwriteconfig6 --file kwinrc --group Effect-diminactive --key Strength 14
  kwriteconfig6 --file kwinrc --group Effect-diminactive --key DimPanels false
  kwriteconfig6 --file kwinrc --group Effect-diminactive --key DimDesktop false
  kwriteconfig6 --file kwinrc --group Effect-diminactive --key DimKeepAbove false
  kwriteconfig6 --file kwinrc --group Effect-diminactive --key DimByGroup true

  # GTK3 / GTK4 sync
  update_gtk_css "$HOME/.config/gtk-3.0/gtk.css"
  update_gtk_css "$HOME/.config/gtk-4.0/gtk.css"
  update_gtk_ini "$HOME/.config/gtk-3.0/settings.ini"
  update_gtk_ini "$HOME/.config/gtk-4.0/settings.ini"

  # Konsole active profile
  update_konsole_profile

  # Companion apps (VS Code, Zed, Powerlevel10k)
  apply_app_themes

  # Wallpaper
  if [[ "$INSTALL_WALLPAPER" -eq 1 ]] && command -v plasma-apply-wallpaperimage >/dev/null 2>&1; then
    local wp_path="$HOME/.local/share/wallpapers/$THEME_ID/contents/images/3840x2160.png"
    if [[ -f "$wp_path" ]]; then
      plasma-apply-wallpaperimage "$wp_path" >/dev/null || true
    fi
  fi

  # Refresh caches & force KWin Aurorae cache reload so updated *rc paddings take effect
  rm -f "$HOME/.cache/plasma_theme_${THEME_ID}.kcache"
  if command -v kbuildsycoca6 >/dev/null 2>&1; then
    kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
  fi
  if command -v qdbus6 >/dev/null 2>&1; then
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "org.kde.breeze"
    qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
    sleep 0.3
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "org.kde.kwin.aurorae.v2"
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme "__aurorae__svg__${THEME_ID}"
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize Normal
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSizeAuto false
    qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
    qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect diminactive >/dev/null 2>&1 || true
  fi

  echo "[done] $THEME_NAME applied cleanly."
  echo "[tip] Restart already-open Qt/GTK apps or Konsole to pick up new fonts and Kvantum styles."
}

backup_current_state
install_files
if [[ "$DO_APPLY" -eq 1 ]]; then
  apply_live
else
  echo "[done] Installed files without changing active desktop (--install-only)."
fi
