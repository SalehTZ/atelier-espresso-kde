#!/usr/bin/env bash
# Atelier Espresso — keyboard shortcut cheat sheet (SUPER + /)
exec rofi -no-custom -i -dmenu -p "Shortcuts" \
  -theme ~/.config/rofi/atelier-espresso.rasi \
  < ~/.config/hypr/shortcuts.txt
