"""Generate the side-by-side Hyprland desktop suite from Atelier Espresso tokens.json.

Targets Hyprland 0.53+ (including Ubuntu 26.04 LTS / resolute universe packages),
using native match:class / match:namespace rule syntax.
"""

from __future__ import annotations

import json
import os
from pathlib import Path


def _write(path: Path, content: str, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    if executable:
        os.chmod(path, 0o755)


def _strip_h(h: str) -> str:
    return h.lstrip("#").lower()


def _rgb(h: str) -> str:
    s = _strip_h(h)
    return f"{int(s[0:2], 16)}, {int(s[2:4], 16)}, {int(s[4:6], 16)}"


def build_hyprland(t: dict, dist_root: Path) -> None:
    c = t["colors"]
    bg, bd, fg, ac, sm, tm = c["bg"], c["border"], c["fg"], c["accent"], c["semantic"], c["terminal"]
    ui = t["fonts"]["ui"]
    mono = t["fonts"]["mono"]
    hroot = dist_root / "hyprland"

    # 1. hypr/hyprland.conf (Hyprland 0.53+ syntax)
    hypr_conf = f"""# Atelier Espresso — Hyprland 0.53+ Configuration
# Blend of Aurora fluid animations + Aylur-style shell UX + Editorial Dark Espresso palette.

# --- Monitors ---
# Matches HDMI-A-1 100Hz; fallback 'preferred,auto,1' covers other displays / Home machine.
monitor = HDMI-A-1,1920x1080@100,0x0,1
monitor = ,preferred,auto,1

# --- Defaults ---
$terminal = kitty
$fileManager = dolphin
$menu = rofi -show drun -show-icons -i -theme ~/.config/rofi/atelier-espresso.rasi
$clipboard = cliphist list | rofi -dmenu -p "Clipboard" -theme ~/.config/rofi/clipboard.rasi | cliphist decode | wl-copy
$controlCenter = swaync-client -t -sw
$powerMenu = wlogout -b 5 -c 20 -r 20 -L 130 -R 130 -T 300 -B 300
$lock = hyprlock

# --- Autostart ---
exec-once = dbus-update-activation-environment --systemd WAYLAND_DISPLAY XDG_CURRENT_DESKTOP XDG_MENU_PREFIX XDG_DATA_DIRS XDG_CONFIG_DIRS
# Unlock KDE wallet (auto-created at KDE login) so org.freedesktop.secrets works without a password prompt
exec-once = /usr/share/libpam-kwallet-common/pam_kwallet_init
exec-once = systemctl --user start hyprpolkitagent || /usr/lib/x86_64-linux-gnu/libexec/polkit-kde-authentication-agent-1
exec-once = pgrep -x waybar >/dev/null || waybar
exec-once = pgrep -x hyprpaper >/dev/null || hyprpaper
exec-once = pgrep -x hypridle >/dev/null || hypridle
exec-once = pgrep -x swaync >/dev/null || swaync
exec-once = wl-paste --type text --watch cliphist store
exec-once = wl-paste --type image --watch cliphist store
exec-once = ~/.config/hypr/xdg-autostart.py
exec-once = notify-send "Atelier Espresso Hyprland" "SUPER+Return Terminal · SUPER+Space Apps · SUPER+N Control Center"

# --- Environment ---
env = XCURSOR_SIZE,24
env = HYPRCURSOR_SIZE,24
env = QT_QPA_PLATFORM,wayland;xcb
env = QT_QPA_PLATFORMTHEME,kde
env = QT_STYLE_OVERRIDE,kvantum-dark
env = QT_AUTO_SCREEN_SCALE_FACTOR,1
env = GDK_BACKEND,wayland,x11,*
# KDE app / MIME lookup parity with Plasma (fixes Dolphin "Choose Application" on every file).
# XDG_MENU_PREFIX makes KDE's ksycoca read /etc/xdg/menus/plasma-applications.menu.
env = XDG_DATA_DIRS,/usr/local/share:/usr/share:$HOME/.local/share/flatpak/exports/share:/var/lib/flatpak/exports/share:/var/lib/snapd/desktop
env = XDG_CONFIG_DIRS,/etc/xdg
env = XDG_MENU_PREFIX,plasma-
env = XDG_CURRENT_DESKTOP,Hyprland
env = XDG_SESSION_TYPE,wayland
env = XDG_SESSION_DESKTOP,Hyprland

# --- Input (parity with KDE kxkbrc: us,ir) ---
input {{
    kb_layout = us,ir
    kb_variant = ,
    # NOTE: no grp:win_space_toggle — it clashes with SUPER+Space (app launcher).
    kb_options = grp:alt_shift_toggle,grp:ralt_rshift_toggle
    follow_mouse = 1
    sensitivity = 0
    repeat_rate = 35
    repeat_delay = 250
    touchpad {{
        natural_scroll = true
    }}
}}

# --- Look & Feel (Aurora energy + Atelier Espresso tokens) ---
general {{
    gaps_in = 6
    gaps_out = 12
    border_size = 2
    col.active_border = rgba({_strip_h(ac["brass"])}ee) rgba({_strip_h(tm["brightYellow"])}dd) rgba({_strip_h(sm["sage"])}cc) 45deg
    col.inactive_border = rgba({_strip_h(bd["outer"])}aa)
    resize_on_border = true
    allow_tearing = false
    layout = dwindle
}}

decoration {{
    rounding = 20
    rounding_power = 2.4
    active_opacity = 0.96
    inactive_opacity = 0.90
    dim_inactive = true
    dim_strength = 0.10

    shadow {{
        enabled = true
        range = 32
        render_power = 3
        color = rgba(030201bb)
        color_inactive = rgba(03020166)
        offset = 0 6
    }}

    blur {{
        enabled = true
        size = 10
        passes = 4
        new_optimizations = true
        ignore_opacity = true
        noise = 0.012
        contrast = 1.08
        brightness = 0.94
        vibrancy = 0.32
    }}
}}

# --- Fluid Aurora Spring-Bezier Animations ---
animations {{
    enabled = true
    bezier = overshot, 0.05, 0.9, 0.1, 1.05
    bezier = fluent, 0.22, 1.0, 0.36, 1.0
    bezier = quick, 0.18, 0.85, 0.28, 1.0
    bezier = liner, 1, 1, 1, 1

    animation = windows, 1, 5, overshot, slide
    animation = windowsIn, 1, 5, overshot, popin 86%
    animation = windowsOut, 1, 4, fluent, popin 88%
    animation = windowsMove, 1, 4, fluent, slide
    animation = border, 1, 8, fluent
    animation = borderangle, 1, 60, liner, loop
    animation = fade, 1, 4, quick
    animation = layersIn, 1, 3, fluent, fade
    animation = layersOut, 1, 2, quick, fade
    animation = workspaces, 1, 5, overshot, slide
    animation = specialWorkspace, 1, 4, fluent, slidevert
}}

dwindle {{
    pseudotile = true
    preserve_split = true
    smart_split = false
    smart_resizing = true
}}

master {{
    new_status = master
}}

misc {{
    force_default_wallpaper = 0
    disable_hyprland_logo = true
    disable_splash_rendering = true
    vfr = true
    animate_manual_resizes = true
    mouse_move_enables_dpms = true
    key_press_enables_dpms = true
}}

# --- Window Rules (Hyprland 0.53+ block syntax) ---
windowrule {{
    name = suppress-maximize
    match:class = .*
    suppress_event = maximize
}}

windowrule {{
    name = float-utilities
    match:class = ^(pavucontrol|org\\.pulseaudio\\.pavucontrol|nm-connection-editor|blueman-manager|org\\.kde\\.kdeconnect\\..*|org\\.gnome\\.Calculator|kdesystemsettings|org\\.kde\\.systemsettings.*|krunner|org\\.kde\\.krunner|kcalc|org\\.kde\\.kcalc|kwalletmanager5|org\\.kde\\.kwalletmanager.*|kclock|org\\.kde\\.kclock|ksshaskpass|org\\.kde\\.ksshaskpass|pinentry.*|polkit-kde-authentication-agent-1|org\\.kde\\.polkit.*|keepassxc|org\\.keepassxc\\.KeePassXC|TelegramDesktop|org\\.telegram\\.desktop.*)$
    float = on
    center = on
}}

windowrule {{
    name = float-dialogs
    match:title = ^(Open File|Open Files|Open Folder|Save File|Save As|Save As\\.\\.\\.|Confirm|File Operations|Choose Application|Choose Files?|Choose Folder|Authentication Required|Enter Password|.*Properties.*|Print|Print Preview|About .*)$
    float = on
    center = on
}}

windowrule {{
    name = kitty-opacity
    match:class = ^(kitty)$
    opacity = 0.92 0.86
}}

# --- Layer Rules (Hyprland 0.53+ match:namespace syntax) ---
layerrule {{
    name = blur-waybar
    match:namespace = ^(waybar)$
    blur = on
    ignore_alpha = 0.25
}}

layerrule {{
    name = blur-swaync-panel
    match:namespace = ^(swaync-control-center)$
    blur = on
    ignore_alpha = 0.25
    animation = slide right
}}

layerrule {{
    name = blur-swaync-notif
    match:namespace = ^(swaync-notification-window)$
    blur = on
    ignore_alpha = 0.25
}}

layerrule {{
    name = blur-rofi
    match:namespace = ^(rofi)$
    blur = on
    ignore_alpha = 0.25
    dim_around = on
}}

layerrule {{
    name = blur-logout
    match:namespace = ^(logout_dialog)$
    blur = on
}}

# --- Keybindings ---
$mainMod = SUPER

bind = $mainMod, Return, exec, $terminal
bind = $mainMod, E, exec, $fileManager
bind = $mainMod, Q, killactive,
bind = ALT, F4, killactive,
bind = $mainMod, slash, exec, ~/.config/hypr/shortcuts.sh
bind = $mainMod, Space, exec, $menu
bind = $mainMod, R, exec, $menu
bind = $mainMod, V, exec, $clipboard
bind = $mainMod, N, exec, $controlCenter
bind = $mainMod, L, exec, $lock
bind = $mainMod, Escape, exec, $powerMenu
bind = $mainMod, T, togglefloating,
bind = $mainMod, F, fullscreen, 0
bind = $mainMod, M, fullscreen, 1
bind = $mainMod, P, pseudo,
bind = $mainMod, C, centerwindow,
bind = $mainMod SHIFT, J, togglesplit,

# Focus movement (Arrows + HJKL; SUPER+L is lock, SUPER+CTRL+L focuses right)
bind = $mainMod, left, movefocus, l
bind = $mainMod, right, movefocus, r
bind = $mainMod, up, movefocus, u
bind = $mainMod, down, movefocus, d
bind = $mainMod, h, movefocus, l
bind = $mainMod CTRL, l, movefocus, r
bind = $mainMod, k, movefocus, u
bind = $mainMod, j, movefocus, d

# Swap windows (move window around the layout)
bind = $mainMod SHIFT, left, movewindow, l
bind = $mainMod SHIFT, right, movewindow, r
bind = $mainMod SHIFT, up, movewindow, u
bind = $mainMod SHIFT, down, movewindow, d
bind = $mainMod SHIFT, h, movewindow, l
bind = $mainMod SHIFT, l, movewindow, r
bind = $mainMod SHIFT, k, movewindow, u
bind = $mainMod SHIFT, j, movewindow, d

# Resize active window (keyboard)
bind = $mainMod CTRL, left, resizeactive, -60 0
bind = $mainMod CTRL, right, resizeactive, 60 0
bind = $mainMod CTRL, up, resizeactive, 0 -60
bind = $mainMod CTRL, down, resizeactive, 0 60
bind = $mainMod ALT, h, resizeactive, -60 0
bind = $mainMod ALT, l, resizeactive, 60 0
bind = $mainMod ALT, k, resizeactive, 0 -60
bind = $mainMod ALT, j, resizeactive, 0 60

# Cycle windows (most-recently used)
bind = ALT, Tab, cyclenext,
bind = ALT SHIFT, Tab, cyclenext, prev
bind = $mainMod, Tab, cyclenext,
bind = $mainMod SHIFT, Tab, cyclenext, prev

# Workspaces 1-9
bind = $mainMod, 1, workspace, 1
bind = $mainMod, 2, workspace, 2
bind = $mainMod, 3, workspace, 3
bind = $mainMod, 4, workspace, 4
bind = $mainMod, 5, workspace, 5
bind = $mainMod, 6, workspace, 6
bind = $mainMod, 7, workspace, 7
bind = $mainMod, 8, workspace, 8
bind = $mainMod, 9, workspace, 9

bind = $mainMod SHIFT, 1, movetoworkspace, 1
bind = $mainMod SHIFT, 2, movetoworkspace, 2
bind = $mainMod SHIFT, 3, movetoworkspace, 3
bind = $mainMod SHIFT, 4, movetoworkspace, 4
bind = $mainMod SHIFT, 5, movetoworkspace, 5
bind = $mainMod SHIFT, 6, movetoworkspace, 6
bind = $mainMod SHIFT, 7, movetoworkspace, 7
bind = $mainMod SHIFT, 8, movetoworkspace, 8
bind = $mainMod SHIFT, 9, movetoworkspace, 9

# Scratchpad
bind = $mainMod, S, togglespecialworkspace, magic
bind = $mainMod SHIFT, S, exec, grim -g "$(slurp)" - | tee ~/Pictures/Screenshots/shot-$(date +%Y%m%d-%H%M%S).png | wl-copy
bind = , Print, exec, grim - | tee ~/Pictures/Screenshots/full-$(date +%Y%m%d-%H%M%S).png | wl-copy

# Scroll workspaces
bind = $mainMod, mouse_down, workspace, e+1
bind = $mainMod, mouse_up, workspace, e-1

# Move / resize with mouse (hold SUPER or ALT)
bindm = $mainMod, mouse:272, movewindow
bindm = $mainMod, mouse:273, resizewindow
bindm = ALT, mouse:272, movewindow
bindm = ALT, mouse:273, resizewindow

# Reload bar/shell quickly (Aylur workflow parity)
bind = CTRL SHIFT, R, exec, pkill waybar; waybar &

# Media & brightness keys
bindel = , XF86AudioRaiseVolume, exec, wpctl set-volume -l 1.5 @DEFAULT_AUDIO_SINK@ 5%+
bindel = , XF86AudioLowerVolume, exec, wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-
bindl = , XF86AudioMute, exec, wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle
bindl = , XF86AudioMicMute, exec, wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle
bindel = , XF86MonBrightnessUp, exec, brightnessctl s 5%+
bindel = , XF86MonBrightnessDown, exec, brightnessctl s 5%-
bindl = , XF86AudioPlay, exec, playerctl play-pause
bindl = , XF86AudioNext, exec, playerctl next
bindl = , XF86AudioPrev, exec, playerctl previous
"""
    _write(hroot / "hypr" / "hyprland.conf", hypr_conf)

    # 1b. hypr/shortcuts.sh + shortcuts.txt (SUPER + / rofi cheat sheet)
    shortcuts_sh = '''#!/usr/bin/env bash
# Atelier Espresso — keyboard shortcut cheat sheet (SUPER + /)
exec rofi -no-custom -i -dmenu -p "Shortcuts" \\
  -theme ~/.config/rofi/atelier-espresso.rasi \\
  < ~/.config/hypr/shortcuts.txt
'''
    _write(hroot / "hypr" / "shortcuts.sh", shortcuts_sh, executable=True)
    shortcuts_txt = """Apps
  SUPER + Return ............ Terminal (kitty)
  SUPER + E ................. File manager (Dolphin)
  SUPER + Space / R ......... App launcher (rofi)
  SUPER + V ................. Clipboard history
  SUPER + N ................. Notification / control center
  SUPER + Escape ............ Power menu (wlogout)
  SUPER + L ................. Lock screen
  SUPER + / ................. This shortcut sheet

Windows
  SUPER + Q / Alt + F4 ...... Close active window
  SUPER + F ................. Fullscreen
  SUPER + M ................. Maximize (keeps bar + gaps)
  SUPER + T ................. Toggle floating
  SUPER + P ................. Toggle pseudo-tile (dwindle)
  SUPER + SHIFT + J ......... Toggle split direction
  SUPER + C ................. Center floating window
  SUPER + SHIFT + arrows .... Swap window with neighbor
  SUPER + SHIFT + HJKL ...... Swap window with neighbor
  SUPER + arrows / HJKL ..... Move focus
  SUPER + CTRL + L .......... Move focus right (SUPER+L is lock)
  Alt + Tab / SUPER + Tab ... Cycle windows
  Alt + SHIFT + Tab ......... Cycle windows backwards
  SUPER + CTRL + arrows ..... Resize active window
  SUPER + ALT + HJKL ........ Resize active window
  SUPER/Alt + LMB drag ...... Move window with mouse
  SUPER/Alt + RMB drag ...... Resize window with mouse

Workspaces
  SUPER + 1..9 .............. Go to workspace 1-9
  SUPER + SHIFT + 1..9 ...... Move active window to workspace
  SUPER + S ................. Toggle scratchpad (special workspace)
  SUPER + mouse wheel ....... Cycle workspaces
  Alt + Shift / RAlt+RShift . Switch keyboard layout (us / ir)

Screenshots & Shell
  SUPER + SHIFT + S ......... Region screenshot → file + clipboard
  Print ..................... Full screenshot → file + clipboard
  CTRL + SHIFT + R .......... Restart waybar
  XF86 media keys ........... Volume, mic mute, brightness, play/pause
"""
    _write(hroot / "hypr" / "shortcuts.txt", shortcuts_txt)

    # 1b2. hypr/xdg-autostart.py — launch XDG autostart apps (KDE autostart parity)
    xdg_autostart_py = '''#!/usr/bin/env python3
"""Start XDG autostart applications inside Hyprland.

User entries in ~/.config/autostart override /etc/xdg/autostart entries by
filename.  Entries written for KDE (OnlyShowIn=KDE, common for KDE apps) still
start when they are user entries; system entries start only when they apply to
Hyprland, so Plasma shell components never spawn on top of Hyprland.  Apps that
are already running are skipped.
"""
from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
from configparser import ConfigParser
from pathlib import Path

DESKTOP = "Hyprland"
COMPAT_USER = {DESKTOP, "KDE"}
SKIP_SYSTEM = {"pam_kwallet_init.desktop"}
WRAPPERS = {"flatpak", "snap", "env", "sh", "bash", "true", "nohup"}
LOG = Path.home() / ".cache" / "atelier-espresso" / "autostart.log"
LOG_LOCK = threading.Lock()


def log(msg: str) -> None:
    with LOG_LOCK:
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%H:%M:%S')} {msg}\\n")


def parse_desktop(path: Path):
    cp = ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    try:
        cp.read(path, encoding="utf-8")
    except (OSError, UnicodeDecodeError, Exception):
        return None
    if not cp.has_section("Desktop Entry"):
        return None
    return cp["Desktop Entry"]


def split_list(value: str | None) -> list[str]:
    return [item.strip() for item in (value or "").split(";") if item.strip()]


def allowed(entry, is_user: bool) -> bool:
    if entry.get("Hidden", "false").strip().lower() == "true":
        return False
    if entry.get("X-GNOME-Autostart-enabled", "true").strip().lower() == "false":
        return False
    only = split_list(entry.get("OnlyShowIn"))
    not_show = split_list(entry.get("NotShowIn"))
    if is_user:
        if only and not (set(only) & COMPAT_USER):
            return False
        if set(not_show) & COMPAT_USER:
            return False
    else:
        if only and DESKTOP not in only:
            return False
        if DESKTOP in not_show:
            return False
    try_exec = entry.get("TryExec", "").strip()
    if try_exec and not shutil.which(try_exec) and not Path(try_exec).is_file():
        return False
    return True


def exec_args(entry) -> list[str]:
    raw = entry.get("Exec", "").strip()
    if not raw:
        return []
    raw = raw.replace("%%", "\\x00")
    raw = re.sub(r"%[fFuUdDnNickvm]", "", raw)
    raw = raw.replace("\\x00", "%")
    try:
        return shlex.split(raw)
    except ValueError:
        return raw.split()


def candidate_names(args: list[str]) -> set[str]:
    names: set[str] = set()
    if not args:
        return names
    i = 0
    while i < len(args) and (args[i] == "env" or "=" in args[i]):
        i += 1
    prog = args[i] if i < len(args) else args[0]
    base = os.path.basename(prog).lower()
    if base == "flatpak":
        for a in args:
            if a.startswith("--command="):
                names.add(os.path.basename(a.split("=", 1)[1]).lower())
        for a in reversed(args):
            if not a.startswith("-") and "." in a:
                names.add(a.lower())
                break
    elif base and base not in WRAPPERS:
        names.add(base)
    return names


def running_names() -> set[str]:
    found: set[str] = set()
    proc = Path("/proc")
    for p in proc.iterdir():
        if not p.name.isdigit():
            continue
        try:
            raw = (p / "cmdline").read_bytes()
        except OSError:
            continue
        for token in raw.decode("utf-8", "ignore").split("\\0"):
            if token:
                found.add(os.path.basename(token).lower())
        try:
            found.add((p / "comm").read_text().strip().lower())
        except OSError:
            pass
    return found


def launch(name: str, args: list[str], delay: int, dry: bool) -> None:
    if delay > 0:
        time.sleep(delay)
    if dry:
        print(f"[dry-run] {name}: {' '.join(args)} (delay {delay}s)")
        return
    try:
        subprocess.Popen(
            args,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
            cwd=str(Path.home()),
        )
        log(f"started {name}: {' '.join(args)}")
    except OSError as exc:
        log(f"failed {name}: {exc}")


def collect_entries() -> list[tuple[Path, bool]]:
    entries: dict[str, tuple[Path, bool]] = {}
    system_dirs = [
        Path(p) / "autostart"
        for p in os.environ.get("XDG_CONFIG_DIRS", "/etc/xdg").split(":")
        if p
    ]
    for d in reversed(system_dirs):
        if d.is_dir():
            for f in sorted(d.glob("*.desktop")):
                entries[f.name] = (f, False)
    user_dir = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "autostart"
    if user_dir.is_dir():
        for f in sorted(user_dir.glob("*.desktop")):
            entries[f.name] = (f, True)
    return [entries[k] for k in sorted(entries)]


def main() -> int:
    dry = "--dry-run" in sys.argv
    if not dry:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        LOG.write_text("", encoding="utf-8")
    seen = running_names()
    threads: list[threading.Thread] = []
    for path, is_user in collect_entries():
        if not is_user and path.name in SKIP_SYSTEM:
            continue
        entry = parse_desktop(path)
        if entry is None or not allowed(entry, is_user):
            continue
        args = exec_args(entry)
        if not args:
            continue
        names = candidate_names(args)
        if not names:
            continue
        if names & seen:
            if dry:
                print(f"[dry-run] skip (running) {path.name}: {' '.join(args)}")
            continue
        seen |= names
        try:
            delay = max(0, int(entry.get("X-GNOME-Autostart-Delay", "0") or 0))
        except ValueError:
            delay = 0
        t = threading.Thread(target=launch, args=(path.name, args, delay, dry), daemon=False)
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
    _write(hroot / "hypr" / "xdg-autostart.py", xdg_autostart_py, executable=True)

    # 1c. xdg-desktop-portal — make the Secret portal (KWallet) available under Hyprland
    # so Chromium/Chrome/Electron keep their keyring-encrypted sessions and passwords.
    portals_conf = """[preferred]
default=hyprland;gtk
org.freedesktop.impl.portal.Secret=kwallet
"""
    _write(hroot / "xdg-desktop-portal" / "portals.conf", portals_conf)

    # 2. hypr/hyprpaper.conf (hyprpaper 0.8+ block syntax)
    _write(
        hroot / "hypr" / "hyprpaper.conf",
        """splash = false
ipc = on

wallpaper {
    monitor =
    path = __WP_PATH__
    fit_mode = cover
}
""".replace("__WP_PATH__", "~/.local/share/wallpapers/AtelierEspresso/contents/images/3840x2160.png"),
    )

    # 3. hypr/hyprlock.conf
    hyprlock_conf = f"""# Atelier Espresso — Hyprlock
general {{
    hide_cursor = true
    grace = 2
}}

background {{
    monitor =
    path = ~/.local/share/wallpapers/AtelierEspresso/contents/images/3840x2160.png
    color = rgba({_strip_h(bg["void"])}ff)
    blur_passes = 3
    blur_size = 7
    noise = 0.015
    contrast = 0.95
    brightness = 0.72
}}

label {{
    monitor =
    text = cmd[update:1000] date +"%H:%M"
    color = rgba({_strip_h(fg["primary"])}f2)
    font_size = 92
    font_family = {ui}
    position = 0, 120
    halign = center
    valign = center
}}

label {{
    monitor =
    text = cmd[update:60000] date +"%A, %d %B"
    color = rgba({_strip_h(ac["brass"])}dd)
    font_size = 18
    font_family = {ui}
    position = 0, 32
    halign = center
    valign = center
}}

input-field {{
    monitor =
    size = 280, 46
    outline_thickness = 2
    dots_size = 0.24
    dots_spacing = 0.28
    dots_center = true
    outer_color = rgba({_strip_h(ac["brass"])}99)
    inner_color = rgba({_strip_h(bg["glassPanel"])}cc)
    font_color = rgba({_strip_h(fg["primary"])}ff)
    fade_on_empty = true
    placeholder_text = <span foreground="#{_strip_h(fg["secondary"])}">Password</span>
    check_color = rgba({_strip_h(sm["sage"])}cc)
    fail_color = rgba({_strip_h(sm["terracotta"])}ee)
    fail_text = <i>$FAIL</i>
    rounding = 23
    position = 0, -48
    halign = center
    valign = center
}}

label {{
    monitor =
    text = $USER
    color = rgba({_strip_h(fg["secondary"])}bb)
    font_size = 13
    font_family = {mono}
    position = 0, -108
    halign = center
    valign = center
}}
"""
    _write(hroot / "hypr" / "hyprlock.conf", hyprlock_conf)

    # 4. hypr/hypridle.conf
    _write(
        hroot / "hypr" / "hypridle.conf",
        """general {
    lock_cmd = pidof hyprlock || hyprlock
    before_sleep_cmd = loginctl lock-session
    after_sleep_cmd = hyprctl dispatch dpms on
}

listener {
    timeout = 300
    on-timeout = brightnessctl -s set 30%
    on-resume = brightnessctl -r
}

listener {
    timeout = 600
    on-timeout = loginctl lock-session
}

listener {
    timeout = 900
    on-timeout = hyprctl dispatch dpms off
    on-resume = hyprctl dispatch dpms on
}
""",
    )

    # 5. Waybar multi-timezone clock script (matches Plasma's Local / Toronto / Tehran wheel-switch!)
    tz_script = '''#!/usr/bin/env python3
"""Multi-timezone Waybar clock with scroll-wheel zone cycling and click format toggle.

Runs as one persistent process in Waybar's continuous custom-module mode and
prints a JSON line each second, instead of spawning a new Python interpreter
every second via an interval.
"""
import datetime
import json
import os
import pathlib
import sys
import time
from zoneinfo import ZoneInfo

STATE = pathlib.Path.home() / ".cache" / "atelier-tz-clock.json"
ZONES = [
    ("Asia/Tehran", "Tehran"),
    ("America/Toronto", "Toronto"),
    ("LOCAL", "Local"),
]


def load_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {"idx": 0, "full": False}


def save_state(s: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s), encoding="utf-8")


def now_in(tz_key: str) -> datetime.datetime:
    if tz_key == "LOCAL":
        return datetime.datetime.now().astimezone()
    return datetime.datetime.now(ZoneInfo(tz_key))


def render() -> dict:
    st = load_state()
    tz_key, label = ZONES[st.get("idx", 0) % len(ZONES)]
    dt = now_in(tz_key)
    if st.get("full"):
        text = dt.strftime(f"%Y-%m-%d  %H:%M:%S  ({label})")
    else:
        text = dt.strftime(f"%a %d %b  %H:%M:%S  ({label})")

    lines = []
    for k, name in ZONES:
        zdt = now_in(k)
        mark = "● " if k == tz_key else "  "
        lines.append(f"{mark}{name:<8} {zdt.strftime('%a %H:%M:%S  (%Z)')}")
    lines.append("")
    lines.append("Scroll: switch timezone · Click: toggle date")

    return {"text": text, "tooltip": "\\n".join(lines), "class": label.lower()}


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    st = load_state()
    if cmd == "next":
        st["idx"] = (st.get("idx", 0) + 1) % len(ZONES)
        save_state(st)
        return
    if cmd == "prev":
        st["idx"] = (st.get("idx", 0) - 1) % len(ZONES)
        save_state(st)
        return
    if cmd == "toggle":
        st["full"] = not st.get("full", False)
        save_state(st)
        return
    if cmd == "--once":
        print(json.dumps(render()))
        return

    # Continuous mode for Waybar (no interval): one JSON object per line.
    while True:
        try:
            print(json.dumps(render()), flush=True)
        except (BrokenPipeError, OSError):
            # Waybar closed the pipe (reload/exit); silence Python's shutdown flush.
            try:
                os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
            except OSError:
                pass
            return
        time.sleep(1)


if __name__ == "__main__":
    main()
'''
    _write(hroot / "waybar" / "tz-clock.py", tz_script, executable=True)

    # 5b. Waybar network menu (rofi + NetworkManager, with icons)
    net_menu_script = r'''#!/usr/bin/env python3
"""Rofi NetworkManager menu for the Waybar network module (with icons).

Click the Waybar network icon to disconnect/connect Wi-Fi and Ethernet, switch
Wi-Fi networks (asking for a password when needed), toggle Wi-Fi or open
network settings. Icons show network type and Wi-Fi signal strength.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROFI_THEME = Path.home() / ".config" / "rofi" / "atelier-espresso.rasi"
ENV = {**os.environ, "LC_ALL": "C"}

ICON_WIFI = "network-wireless-symbolic"
ICON_WIFI_OFF = "network-wireless-disabled-symbolic"
ICON_WIFI_DISC = "network-wireless-disconnected-symbolic"
ICON_WIRED = "network-wired-symbolic"
ICON_WIRED_OFF = "network-wired-disconnected-symbolic"
ICON_SETTINGS = "preferences-system-network"


def run(cmd: list[str], timeout: int = 40) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, text=True, capture_output=True, env=ENV, timeout=timeout)


def notify(message: str) -> None:
    if shutil.which("notify-send"):
        subprocess.run(["notify-send", "-a", "Network", "Network", message], env=ENV)


def signal_icon(signal: str) -> str:
    try:
        s = int(signal)
    except ValueError:
        s = 0
    if s >= 75:
        return "network-wireless-signal-excellent-symbolic"
    if s >= 50:
        return "network-wireless-signal-good-symbolic"
    if s >= 25:
        return "network-wireless-signal-weak-symbolic"
    return "network-wireless-signal-none-symbolic"


def devices() -> list[dict[str, str]]:
    res = run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device", "status"])
    out = []
    for line in res.stdout.splitlines():
        parts = line.split(":", 3)
        if len(parts) < 4:
            continue
        dev, typ, state, conn = parts
        out.append({"device": dev, "type": typ, "state": state, "connection": conn})
    return out


def wifi_networks() -> list[dict[str, str]]:
    res = run(["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list", "--rescan", "yes"])
    seen: dict[str, dict[str, str]] = {}
    for line in res.stdout.splitlines():
        parts = line.split(":", 3)
        if len(parts) < 4:
            continue
        in_use, ssid, signal, security = parts
        ssid = ssid.strip()
        if not ssid:
            continue
        item = {"ssid": ssid, "signal": signal.strip(), "security": security.strip(), "in_use": in_use.strip() == "*"}
        old = seen.get(ssid)
        if old is None or (item["in_use"] and not old["in_use"]):
            seen[ssid] = item
    nets = list(seen.values())
    nets.sort(key=lambda n: (not n["in_use"], -int(n["signal"] or 0)))
    return nets


def saved_ethernet() -> list[str]:
    res = run(["nmcli", "-t", "-f", "NAME,TYPE,DEVICE", "connection", "show"])
    names = []
    for line in res.stdout.splitlines():
        parts = line.split(":", 2)
        if len(parts) < 3:
            continue
        name, typ, dev = parts
        if typ != "802-3-ethernet" or not name:
            continue
        if name.startswith(("veth", "br-", "docker", "lxc", "virbr")):
            continue
        names.append(name)
    return names


def build_menu() -> tuple[list[tuple[str, str]], dict[str, tuple[str, ...]]]:
    entries: list[tuple[str, str]] = []
    actions: dict[str, tuple[str, ...]] = {}

    def add(label: str, icon: str, action: tuple[str, ...]) -> None:
        entries.append((label, icon))
        actions[label] = action

    devs = devices()
    eth_devs = [d for d in devs if d["type"] == "ethernet" and not d["state"].startswith("connected (externally)")]

    for d in devs:
        if (
            d["type"] in {"wifi", "ethernet"}
            and d["state"].startswith("connected")
            and "externally" not in d["state"]
            and not d["device"].startswith(("veth", "br-", "docker", "lxc", "virbr"))
            and d["connection"]
        ):
            label = f"Disconnect  {d['connection']}  ({d['device']})"
            icon = ICON_WIFI_DISC if d["type"] == "wifi" else ICON_WIRED_OFF
            add(label, icon, ("disconnect", d["device"]))

    for n in wifi_networks():
        if n["in_use"]:
            continue
        sec = "Open" if not n["security"] or n["security"] == "--" else n["security"]
        add(f"Wi-Fi  {n['ssid']}  {sec}", signal_icon(n["signal"]), ("wifi", n["ssid"]))

    active_eth_conns = {d["connection"] for d in eth_devs if d["state"].startswith("connected")}
    eth_dev = eth_devs[0]["device"] if eth_devs else ""
    for name in saved_ethernet():
        if name in active_eth_conns:
            continue
        add(f"Connect Ethernet  {name}", ICON_WIRED, ("eth", name, eth_dev))

    radio = run(["nmcli", "radio", "wifi"]).stdout.strip()
    if radio == "enabled":
        add("Turn Wi-Fi off", ICON_WIFI_OFF, ("wifi-off",))
    elif radio == "disabled":
        add("Turn Wi-Fi on", ICON_WIFI, ("wifi-on",))

    add("Network settings…", ICON_SETTINGS, ("settings",))
    return entries, actions


def ask_password(ssid: str) -> str:
    if shutil.which("kdialog"):
        res = run(["kdialog", "--title", "Connect to Wi-Fi", "--password", f"Password for {ssid}"])
        return res.stdout.rstrip("\n") if res.returncode == 0 else ""
    if shutil.which("zenity"):
        res = run(["zenity", "--password", f"--title=Connect to {ssid}"])
        return res.stdout.rstrip("\n") if res.returncode == 0 else ""
    return ""


def connect_wifi(ssid: str) -> None:
    res = run(["nmcli", "-w", "25", "device", "wifi", "connect", ssid])
    if res.returncode == 0:
        notify(f"Connected to {ssid}")
        return
    lower = (res.stderr + res.stdout).lower()
    if any(token in lower for token in ("secrets were required", "password", "passphrase", "802-1x")):
        password = ask_password(ssid)
        if password:
            res = run(["nmcli", "-w", "25", "device", "wifi", "connect", ssid, "password", password])
            if res.returncode == 0:
                notify(f"Connected to {ssid}")
                return
    notify(f"Failed to connect to {ssid}: {(res.stderr or res.stdout).strip()}")


def main() -> int:
    if shutil.which("nmcli") is None:
        notify("NetworkManager (nmcli) not found")
        return 1
    entries, actions = build_menu()
    if "--print" in sys.argv:
        for label, icon in entries:
            print(f"{icon:48s} {label}")
        return 0
    if not entries:
        notify("No network actions available")
        return 0
    rofi_input = "\n".join(f"{label}\0icon\x1f{icon}" for label, icon in entries) + "\n"
    cmd = [
        "rofi", "-dmenu", "-i", "-no-custom", "-show-icons",
        "-p", "Network", "-theme", str(ROFI_THEME),
        "-theme-str", 'entry { placeholder: "Filter networks…"; }',
    ]
    res = subprocess.run(cmd, input=rofi_input, text=True, capture_output=True, env=ENV)
    raw = res.stdout.rstrip("\n")
    choice = raw.split("\0", 1)[0].strip()
    if res.returncode != 0 or not choice or choice not in actions:
        return 0
    act = actions[choice]
    kind = act[0]
    if kind == "disconnect":
        r = run(["nmcli", "device", "disconnect", act[1]])
        notify("Disconnected" if r.returncode == 0 else f"Disconnect failed: {r.stderr.strip()}")
    elif kind == "wifi":
        connect_wifi(act[1])
    elif kind == "eth":
        r = run(["nmcli", "-w", "25", "connection", "up", "id", act[1]])
        if r.returncode != 0 and len(act) > 2 and act[2]:
            r = run(["nmcli", "-w", "25", "device", "connect", act[2]])
        notify(f"Connected {act[1]}" if r.returncode == 0 else f"Ethernet failed: {r.stderr.strip()}")
    elif kind == "wifi-off":
        run(["nmcli", "radio", "wifi", "off"])
        notify("Wi-Fi off")
    elif kind == "wifi-on":
        run(["nmcli", "radio", "wifi", "on"])
        notify("Wi-Fi on")
    elif kind == "settings":
        subprocess.Popen(["nm-connection-editor"], env=ENV, start_new_session=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
    _write(hroot / "waybar" / "network-menu.py", net_menu_script, executable=True)

    # 6. Waybar config.jsonc
    waybar_cfg = {
        "layer": "top",
        "position": "top",
        "height": 34,
        "margin-top": 8,
        "margin-left": 12,
        "margin-right": 12,
        "spacing": 8,
        "modules-left": ["hyprland/workspaces", "hyprland/window"],
        "modules-center": ["custom/tzclock"],
        "modules-right": [
            "cpu",
            "memory",
            "pulseaudio",
            "network",
            "hyprland/language",
            "tray",
            "custom/controlcenter",
        ],
        "hyprland/workspaces": {
            "disable-scroll": False,
            "all-outputs": True,
            "format": "{name}",
            "persistent-workspaces": {"*": 3},
        },
        "hyprland/window": {
            "max-length": 42,
            "separate-outputs": True,
            "rewrite": {"": "Desktop"},
        },
        "custom/tzclock": {
            "exec": "~/.config/waybar/tz-clock.py",
            "return-type": "json",
            "on-click": "~/.config/waybar/tz-clock.py toggle",
            "on-scroll-up": "~/.config/waybar/tz-clock.py next",
            "on-scroll-down": "~/.config/waybar/tz-clock.py prev",
            "tooltip": True,
        },
        "cpu": {
            "interval": 2,
            "format": "\u2002{usage}%",
            "tooltip": True,
        },
        "memory": {
            "interval": 3,
            "format": "\u2002{percentage}%",
            "tooltip-format": "RAM: {used:0.1f}G / {total:0.1f}G\nSwap: {swapUsed:0.1f}G / {swapTotal:0.1f}G",
        },
        "pulseaudio": {
            "format": "{icon}\u2002{volume}%",
            "format-muted": "󰖁\u2002muted",
            "format-icons": {"default": ["󰕿", "󰖀", "󰕾"]},
            "on-click": "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle",
            "on-click-right": "pavucontrol",
            "scroll-step": 5,
        },
        "network": {
            "format-wifi": "󰤨\u2002{essid}",
            "format-ethernet": "󰈀",
            "format-disconnected": "󰤭",
            "tooltip-format": "{ifname} · {ipaddr}/{cidr}",
            "on-click": "~/.config/waybar/network-menu.py",
            "on-click-right": "nm-connection-editor",
        },
        "hyprland/language": {
            "format": "{}",
            "format-en": "EN",
            "format-fa": "FA",
            "on-click": "hyprctl switchxkblayout current next",
        },
        "tray": {
            "icon-size": 17,
            "spacing": 8,
        },
        "custom/controlcenter": {
            "format": "󰂚",
            "tooltip-format": "Control Center (SUPER+N)",
            "on-click": "swaync-client -t -sw",
            "on-click-right": "wlogout -b 5 -c 20 -r 20 -L 130 -R 130 -T 300 -B 300",
        },
    }
    _write(hroot / "waybar" / "config.jsonc", json.dumps(waybar_cfg, indent=2) + "\n")

    # 7. Waybar style.css (3 Smoked Espresso Glass islands with 1px Antique Brass rim)
    waybar_css = f"""/* Atelier Espresso — Waybar Floating Islands */
* {{
  font-family: "{ui}", "{mono}", sans-serif;
  font-size: 12.5px;
  font-weight: 500;
  border: none;
  box-shadow: none;
  min-height: 0;
}}

window#waybar {{
  background: transparent;
  color: {fg["primary"]};
}}

/* Left, Center, Right Smoked Espresso Glass Islands */
.modules-left,
.modules-center,
.modules-right {{
  background: rgba({_rgb(bg["glassPanel"])}, 0.62);
  border: 1px solid rgba({_rgb(ac["brass"])}, 0.42);
  border-radius: 20px;
  padding: 2px 12px;
  box-shadow: inset 0 1px 0 rgba(244, 236, 224, 0.14), inset 0 -1px 0 rgba(0, 0, 0, 0.28), 0 10px 28px rgba(0, 0, 0, 0.38);
}}

#workspaces {{
  margin: 2px 4px 2px 0;
}}

#workspaces button {{
  padding: 2px 9px;
  margin: 2px 2px;
  border-radius: 999px;
  color: {fg["secondary"]};
  background: transparent;
  transition: all 180ms cubic-bezier(0.22, 1, 0.36, 1);
}}

#workspaces button:hover {{
  color: {fg["primary"]};
  background: rgba({_rgb(bg["surfaceHover"])}, 0.72);
}}

#workspaces button.active {{
  color: {fg["onAccent"]};
  background: {ac["brass"]};
  font-weight: 700;
  padding: 2px 14px;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.22);
}}

#workspaces button.urgent {{
  color: {fg["onAccent"]};
  background: {sm["terracotta"]};
}}

#window {{
  color: {fg["secondary"]};
  padding: 0 8px 0 10px;
  border-left: 1px solid rgba({_rgb(bd["glassOuterHex"])}, 0.12);
}}

#custom-tzclock {{
  color: {fg["primary"]};
  font-weight: 600;
  padding: 0 12px;
  letter-spacing: 0.2px;
}}

#cpu,
#memory,
#pulseaudio,
#network,
#language,
#tray,
#custom-controlcenter {{
  padding: 0 10px;
  color: {fg["primary"]};
}}

#cpu {{
  color: {fg["primary"]};
}}

#memory {{
  color: {ac["brassHover"]};
}}

#pulseaudio.muted {{
  color: {sm["terracotta"]};
}}

#network.disconnected {{
  color: {sm["terracotta"]};
}}

#language {{
  color: {ac["brass"]};
  font-family: "{mono}", monospace;
  font-size: 11px;
  font-weight: 700;
  background: rgba({_rgb(ac["brass"])}, 0.14);
  border-radius: 999px;
  margin: 4px 4px;
  padding: 0 8px;
}}

#tray {{
  border-left: 1px solid rgba({_rgb(bd["glassOuterHex"])}, 0.12);
  padding-left: 10px;
}}

#custom-controlcenter {{
  color: {ac["brass"]};
  padding: 0 6px 0 10px;
}}

tooltip {{
  background: rgba({_rgb(bg["glassMenu"])}, 0.78);
  border: 1px solid rgba({_rgb(ac["brass"])}, 0.42);
  border-radius: 14px;
  color: {fg["primary"]};
  box-shadow: inset 0 1px 0 rgba(244, 236, 224, 0.12), 0 10px 28px rgba(0, 0, 0, 0.40);
}}

tooltip label {{
  font-family: "{mono}", monospace;
  font-size: 12px;
  padding: 4px 6px;
}}
"""
    _write(hroot / "waybar" / "style.css", waybar_css)

    # 8. SwayNC (Aylur-style slide-out Control Center)
    swaync_cfg = {
        "positionX": "right",
        "positionY": "top",
        "layer": "overlay",
        "control-center-layer": "top",
        "layer-shell": True,
        "cssPriority": "application",
        "control-center-margin-top": 0,
        "control-center-margin-right": 0,
        "control-center-margin-bottom": 0,
        "control-center-margin-left": 0,
        "control-center-width": 400,
        "notification-window-width": 380,
        "timeout": 6,
        "timeout-low": 3,
        "timeout-critical": 0,
        "fit-to-screen": True,
        "widgets": [
            "title",
            "dnd",
            "mpris",
            "volume",
            "backlight",
            "buttons-grid",
            "notifications",
        ],
        "widget-config": {
            "title": {"text": "Control Center", "clear-all-button": True, "button-text": "Clear"},
            "dnd": {"text": "Do Not Disturb"},
            "mpris": {"image-size": 68, "image-radius": 10},
            "volume": {"label": "󰕾", "show-per-app": True},
            "backlight": {"label": "󰃠"},
            "buttons-grid": {
                "actions": [
                    {"label": "󰤨", "command": "nm-connection-editor"},
                    {"label": "󰂯", "command": "blueman-manager"},
                    {"label": "󰕾", "command": "pavucontrol"},
                    {"label": "󰌾", "command": "hyprlock"},
                    {"label": "󰐥", "command": "wlogout -b 5 -c 20 -r 20 -L 130 -R 130 -T 300 -B 300"},
                ]
            },
        },
    }
    _write(hroot / "swaync" / "config.json", json.dumps(swaync_cfg, indent=2) + "\n")

    swaync_css = f"""/* Atelier Espresso — SwayNC Control Center */
* {{
  font-family: "{ui}", "{mono}", sans-serif;
}}

.control-center {{
  background: rgba({_rgb(bg["glassPanel"])}, 0.66);
  border: 1px solid rgba({_rgb(ac["brass"])}, 0.44);
  border-radius: 22px 0 0 22px;
  color: {fg["primary"]};
  padding: 16px 14px;
  box-shadow: inset 1px 0 0 rgba(244, 236, 224, 0.12), -12px 0 40px rgba(0, 0, 0, 0.45);
}}

.notification-row .notification-background .notification {{
  background: rgba({_rgb(bg["surface"])}, 0.76);
  border: 1px solid rgba({_rgb(bd["glassOuterHex"])}, 0.16);
  border-radius: 16px;
  color: {fg["primary"]};
  box-shadow: inset 0 1px 0 rgba(244, 236, 224, 0.10), 0 6px 18px rgba(0, 0, 0, 0.30);
}}

.widget-title {{
  color: {fg["primary"]};
  font-size: 16px;
  font-weight: 700;
  margin-bottom: 6px;
}}

.widget-title > button {{
  background: rgba({_rgb(bg["surface"])}, 0.68);
  color: {ac["brass"]};
  border: 1px solid rgba({_rgb(ac["brass"])}, 0.42);
  border-radius: 999px;
  padding: 4px 12px;
  box-shadow: inset 0 1px 0 rgba(244, 236, 224, 0.10);
}}

.widget-dnd > switch {{
  background: {bg["surfaceActive"]};
  border-radius: 999px;
}}

.widget-dnd > switch:checked {{
  background: {ac["brass"]};
}}

.widget-mpris {{
  background: rgba({_rgb(bg["surface"])}, 0.64);
  border: 1px solid rgba({_rgb(bd["glassOuterHex"])}, 0.16);
  border-radius: 16px;
  padding: 10px;
  box-shadow: inset 0 1px 0 rgba(244, 236, 224, 0.10);
}}

.widget-volume trough,
.widget-backlight trough {{
  background: {bg["surfaceActive"]};
  border-radius: 999px;
  min-height: 6px;
}}

.widget-volume highlight,
.widget-backlight highlight {{
  background: {ac["brass"]};
  border-radius: 999px;
}}

.widget-buttons-grid > flowbox > flowboxchild > button {{
  background: rgba({_rgb(bg["surface"])}, 0.70);
  color: {fg["primary"]};
  border: 1px solid rgba({_rgb(bd["glassOuterHex"])}, 0.16);
  border-radius: 14px;
  padding: 10px 0;
  margin: 4px;
  font-size: 18px;
  box-shadow: inset 0 1px 0 rgba(244, 236, 224, 0.10);
}}

.widget-buttons-grid > flowbox > flowboxchild > button:hover {{
  background: {bg["surfaceHover"]};
  border-color: rgba({_rgb(ac["brass"])}, 0.45);
  color: {ac["brass"]};
}}
"""
    _write(hroot / "swaync" / "style.css", swaync_css)

    # 9. Rofi launcher & clipboard
    rofi_rasi = f"""/* Atelier Espresso — Rofi Wayland Launcher */
* {{
  font: "{ui} 11";
  background-color: transparent;
  text-color: {fg["primary"]};
}}

window {{
  width: 560px;
  background-color: rgba({ _rgb(bg["glassPanel"]) }, 0.70);
  border: 1px solid;
  border-color: rgba({ _rgb(ac["brass"]) }, 0.46);
  border-radius: 22px;
  padding: 20px;
}}

inputbar {{
  background-color: rgba({ _rgb(bg["surface"]) }, 0.66);
  border: 1px solid;
  border-color: rgba({ _rgb(bd["glassOuterHex"]) }, 0.16);
  border-radius: 14px;
  padding: 10px 14px;
  margin: 0 0 12px 0;
  spacing: 10px;
  children: [prompt, entry];
}}

prompt {{
  text-color: {ac["brass"]};
  font: "{ui} Bold 11";
}}

entry {{
  placeholder: "Search apps...";
  placeholder-color: {fg["muted"]};
}}

listview {{
  lines: 7;
  columns: 1;
  spacing: 4px;
  scrollbar: false;
}}

element {{
  padding: 9px 12px;
  border-radius: 10px;
  spacing: 12px;
}}

element selected {{
  background-color: rgba({ _rgb(ac["brass"]) }, 0.24);
  text-color: {fg["primary"]};
  border: 1px solid;
  border-color: rgba({ _rgb(ac["brass"]) }, 0.50);
}}

element-icon {{
  size: 26px;
}}
"""
    _write(hroot / "rofi" / "atelier-espresso.rasi", rofi_rasi)
    _write(
        hroot / "rofi" / "clipboard.rasi",
        rofi_rasi.replace('placeholder: "Search apps...";', 'placeholder: "Filter clipboard...";')
        .replace("width: 560px;", "width: 640px;")
        .replace("lines: 7;", "lines: 10;"),
    )

    # 10. wlogout
    wlogout_layout = """{
    "label" : "lock",
    "action" : "hyprlock",
    "text" : "Lock",
    "keybind" : "l"
}
{
    "label" : "suspend",
    "action" : "systemctl suspend",
    "text" : "Suspend",
    "keybind" : "s"
}
{
    "label" : "logout",
    "action" : "hyprctl dispatch exit",
    "text" : "Logout",
    "keybind" : "e"
}
{
    "label" : "reboot",
    "action" : "systemctl reboot",
    "text" : "Reboot",
    "keybind" : "r"
}
{
    "label" : "shutdown",
    "action" : "systemctl poweroff",
    "text" : "Shutdown",
    "keybind" : "p"
}
"""
    _write(hroot / "wlogout" / "layout", wlogout_layout)

    wl_icon_color = ac["brassHover"]
    wlogout_icons = {
        "lock": f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" fill="none" stroke="{wl_icon_color}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round">
  <rect x="60" y="112" width="136" height="104" rx="22"/>
  <path d="M88 112V84a40 40 0 0 1 80 0v28"/>
  <circle cx="128" cy="158" r="10" fill="{wl_icon_color}" stroke="none"/>
  <path d="M128 164v24"/>
</svg>
''',
        "suspend": f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" fill="none" stroke="{wl_icon_color}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round">
  <path d="M168 148a60 60 0 1 1-62-84 48 48 0 0 0 62 84Z"/>
  <path d="M196 68l5 12 12 5-12 5-5 12-5-12-12-5 12-5Z"/>
</svg>
''',
        "logout": f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" fill="none" stroke="{wl_icon_color}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round">
  <path d="M112 60H68a16 16 0 0 0-16 16v104a16 16 0 0 0 16 16h44"/>
  <path d="M108 128h92"/>
  <path d="M168 96l32 32-32 32"/>
</svg>
''',
        "reboot": f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" fill="none" stroke="{wl_icon_color}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round">
  <path d="M194 128a66 66 0 1 1-19-47"/>
  <path d="M194 62v46h-46"/>
</svg>
''',
        "shutdown": f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" fill="none" stroke="{wl_icon_color}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round">
  <path d="M178 82a70 70 0 1 1-100 0"/>
  <path d="M128 48v92"/>
</svg>
''',
    }
    for name, svg in wlogout_icons.items():
        _write(hroot / "wlogout" / "icons" / f"{name}.svg", svg)

    wlogout_css = f"""* {{
  font-family: "{ui}", sans-serif;
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.04em;
  background-image: none;
  box-shadow: none;
}}

window {{
  background-color: rgba({_rgb(bg["void"])}, 0.66);
}}

button {{
  color: {fg["primary"]};
  background-color: rgba({_rgb(bg["surface"])}, 0.66);
  border: 1px solid rgba({_rgb(bd["glassOuterHex"])}, 0.24);
  border-radius: 24px;
  margin: 12px;
  padding: 24px;
  background-repeat: no-repeat;
  background-position: center 42%;
  background-size: 96px 96px;
  box-shadow: inset 0 1px 0 rgba(244, 236, 224, 0.16), 0 18px 44px rgba(0, 0, 0, 0.46);
}}

button:hover,
button:focus {{
  background-color: rgba({_rgb(ac["brass"])}, 0.28);
  border: 1px solid {ac["brass"]};
  color: {ac["brassHover"]};
  box-shadow: inset 0 1px 0 rgba(244, 236, 224, 0.22), 0 0 0 1px rgba({_rgb(ac["brass"])}, 0.35), 0 18px 48px rgba(0, 0, 0, 0.5);
}}

#lock {{
  background-image: image(url("icons/lock.svg"), url("/usr/share/wlogout/icons/lock.png"));
}}

#suspend {{
  background-image: image(url("icons/suspend.svg"), url("/usr/share/wlogout/icons/suspend.png"));
}}

#logout {{
  background-image: image(url("icons/logout.svg"), url("/usr/share/wlogout/icons/logout.png"));
}}

#reboot {{
  background-image: image(url("icons/reboot.svg"), url("/usr/share/wlogout/icons/reboot.png"));
}}

#shutdown {{
  background-image: image(url("icons/shutdown.svg"), url("/usr/share/wlogout/icons/shutdown.png"));
}}
"""
    _write(hroot / "wlogout" / "style.css", wlogout_css)

    # 11. Kitty (primary terminal, Aurora parity)
    kitty_conf = f"""# Atelier Espresso — Kitty
font_family      {mono}
font_size        11.0
bold_font        auto
italic_font      auto
bold_italic_font auto

background_opacity 0.82
background_blur    1
window_padding_width 14
confirm_os_window_close 0
cursor_shape     beam
cursor_blink_interval 0.6

foreground       {fg["primary"]}
background       {bg["canvas"]}
selection_foreground {fg["onAccent"]}
selection_background {ac["brass"]}
cursor           {ac["brass"]}
cursor_text_color {bg["canvas"]}
url_color        {sm["link"]}

active_tab_foreground   {fg["onAccent"]}
active_tab_background   {ac["brass"]}
inactive_tab_foreground {fg["secondary"]}
inactive_tab_background {bg["surface"]}

color0  {tm["black"]}
color1  {tm["red"]}
color2  {tm["green"]}
color3  {tm["yellow"]}
color4  {tm["blue"]}
color5  {tm["magenta"]}
color6  {tm["cyan"]}
color7  {tm["white"]}
color8  {tm["brightBlack"]}
color9  {tm["brightRed"]}
color10 {tm["brightGreen"]}
color11 {tm["brightYellow"]}
color12 {tm["brightBlue"]}
color13 {tm["brightMagenta"]}
color14 {tm["brightCyan"]}
color15 {tm["brightWhite"]}
"""
    _write(hroot / "kitty" / "kitty.conf", kitty_conf)

    # 12. Fastfetch (Aurora flair)
    ff_cfg = {
        "$schema": "https://github.com/fastfetch-cli/fastfetch/raw/dev/doc/json_schema.json",
        "logo": {"padding": {"top": 1, "left": 2}},
        "display": {"separator": "  ·  ", "color": {"keys": "yellow", "title": "yellow"}},
        "modules": ["title", "separator", "os", "kernel", "wm", "terminal", "cpu", "memory", "uptime", "break", "colors"],
    }
    _write(hroot / "fastfetch" / "config.jsonc", json.dumps(ff_cfg, indent=2) + "\n")

    # 13. Cava (brass -> sage -> terracotta audio visualizer)
    cava_conf = f"""[general]
framerate = 60
bars = 32

[color]
gradient = 1
gradient_count = 4
gradient_color_1 = '{sm["sage"]}'
gradient_color_2 = '{ac["brass"]}'
gradient_color_3 = '{sm["ochre"]}'
gradient_color_4 = '{sm["terracotta"]}'
"""
    _write(hroot / "cava" / "config", cava_conf)

    # 14. btop theme
    btop_theme = f"""# Atelier Espresso — btop theme
theme[main_bg]="{bg['canvas']}"
theme[main_fg]="{fg['primary']}"
theme[title]="{ac['brass']}"
theme[hi_fg]="{ac['brassHover']}"
theme[selected_bg]="{ac['brassSoft']}"
theme[selected_fg]="{ac['brassHover']}"
theme[inactive_fg]="{fg['muted']}"
theme[proc_misc]="{sm['sage']}"
theme[cpu_box]="{ac['brass']}"
theme[mem_box]="{sm['sage']}"
theme[net_box]="{sm['link']}"
theme[proc_box]="{bd['outerStrong']}"
theme[div_line]="{bd['subtle']}"
theme[temp_start]="{sm['sage']}"
theme[temp_mid]="{sm['ochre']}"
theme[temp_end]="{sm['terracotta']}"
theme[cpu_start]="{sm['sage']}"
theme[cpu_mid]="{ac['brass']}"
theme[cpu_end]="{sm['terracotta']}"
theme[free_start]="{sm['sage']}"
theme[free_mid]="{sm['sage']}"
theme[free_end]="{ac['brass']}"
theme[used_start]="{ac['brass']}"
theme[used_mid]="{sm['ochre']}"
theme[used_end]="{sm['terracotta']}"
theme[download_start]="{sm['link']}"
theme[download_end]="{ac['brass']}"
theme[upload_start]="{sm['sage']}"
theme[upload_end]="{sm['ochre']}"
"""
    _write(hroot / "btop" / "themes" / "atelier-espresso.theme", btop_theme)
