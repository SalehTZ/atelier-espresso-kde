# Atelier Espresso

An editorial dark desktop suite for **KDE Plasma 6** — warm charcoal-espresso surfaces (`#12100E`), **Antique Brass (`#C8A46B`)** active frames and accents, **Muted Sage (`#8FA68B`)** status cues, **Smoked Espresso Glass** panels and menus, **Sculpted Editorial Dots** window buttons, bundled **Plus Jakarta Sans** typography, custom espresso-and-brass icons, a procedural 4K wallpaper, and matching **VS Code**, **Zed**, **Powerlevel10k**, and **Starship** themes.

![Atelier Espresso Preview](docs/preview.png)

> Tested on **Kubuntu 26.04 LTS · KDE Plasma 6.6.7 (Wayland) · Qt 6.10.2**. User-level install — zero `sudo` required.

## Highlights

- **Unmistakable Active Windows** — `1.5px` Antique Brass active border on all four edges (`BorderSize=Normal`), elevated warm-espresso titlebar (`#1D1915` active vs. `#0E0C0A` inactive), layered shadows, and subtle KWin `Dim Inactive` (`14%`).
- **Smoked Espresso Glass Chrome** — KWin-blurred floating panels, menus, and tooltips paired with crisp, solid matte `#12100E` application content areas.
- **Sculpted Editorial Dots** — Calm brass-rimmed stone dots at rest that glow muted terracotta (close), antique brass (maximize), and sage (minimize) on hover.
- **Custom Icon Overlay** — 120+ scalable dark-espresso & antique-brass `places/` folders, `mimetypes/` file cards, and crisp **Phosphor Light** (`MIT`) system tray & status icons (muted volume in Smoked Terracotta `#C9735B` at full opacity so it never vanishes) inheriting `Papirus-Dark` → `breeze-dark` → `hicolor`.
- **Whole Dev Stack Included** — Matching **Konsole**, **GTK 3/4**, **VS Code** (offline local extension), **Zed**, **Powerlevel10k**, and **Starship** themes.
- **Non-Destructive & Reversible** — Auto-backups before every change, preserves your panel widgets, KZones layouts, and titlebar button order (`ButtonsOnLeft` / `ButtonsOnRight`).

![Active vs Inactive Window Frame](docs/active-frame.png)

## Quick Install

### Prerequisites
- KDE Plasma 6 (Wayland or X11)
- Kvantum for Qt6 (`sudo apt install qt6-style-kvantum` on Ubuntu/Kubuntu, `sudo pacman -S kvantum` on Arch, `sudo dnf install kvantum` on Fedora)
- Optional: `Papirus-Dark` icons (fallback) and `JetBrainsMono Nerd Font` (monospace)

### Install via Git
```bash
git clone https://github.com/SalehTZ/atelier-espresso-kde.git
cd atelier-espresso-kde
./install.sh --apply
```

### Flags
| Flag | Behavior |
| :--- | :--- |
| `--apply` *(default)* | Back up current config, install files, and apply live. |
| `--install-only` | Back up and install into System Settings without switching live. |
| `--no-wallpaper` | Keep your existing wallpaper. |
| `--no-fonts` | Skip installing/setting `Plus Jakarta Sans`. |
| `--no-apps` | Skip VS Code, Zed, and Powerlevel10k themes. |

Restart already-open Qt/GTK apps, Konsole, VS Code, or Zed once so they pick up the new theme and fonts.

## Companion Themes

All app themes are prebuilt in `dist/apps/`:
- **VS Code**: `dist/apps/vscode/atelier-espresso-theme/` (installed automatically into `~/.vscode/extensions/`).
- **Zed**: `dist/apps/zed/atelier-espresso.json` (installed to `~/.config/zed/themes/`).
- **Powerlevel10k**: `dist/apps/zsh/atelier-espresso-p10k.zsh` (source after `~/.p10k.zsh`, or auto-installed to `$ZDOTDIR/65-atelier-espresso-p10k.zsh`).
- **Starship**: copy `dist/apps/zsh/atelier-espresso-starship.toml` to `~/.config/starship.toml`.
- **Panel Colorizer (Hyprland-style floating islands)**: install [`luisbocanegra.panel.colorizer`](https://github.com/luisbocanegra/plasma-panel-colorizer) and copy `dist/apps/panel-colorizer/atelier-espresso-islands/` into `~/.config/panel-colorizer/presets/`, then enable **Widget islands** (`org.kde.plasma.panelspacer` separator).

## Side-by-Side Hyprland Suite

Also includes a complete **Hyprland `0.53+`** setup (Aurora spring-bezier animations + Aylur-style shell UX using `waybar`, `swaync`, `rofi`, `wlogout`, `hyprlock`, `hypridle`, `hyprpaper`, `kitty`, `fastfetch`, `cava`, and `btop`) generated from the same `tokens.json` — leaves KDE Plasma untouched:

```bash
./install-hyprland.sh
```

The installer backs up any existing configs and prints the exact one-line `sudo apt install` command for any missing Ubuntu 26.04 packages. Pick **Hyprland** or **Plasma (Wayland)** at the login screen anytime.

Hyprland suite highlights:

- **Complete window management** — `Alt+F4` or `SUPER+Q` closes; `SUPER+SHIFT+arrows/HJKL` swaps tiles; `SUPER+CTRL+arrows` or `SUPER+ALT+HJKL` resizes; `Alt+Tab` / `SUPER+Tab` cycles windows; hold `SUPER` or `Alt` and drag LMB/RMB to move or resize with the mouse.
- **Aurora Glass finish (0.53-safe, no plugins)** — deep 10/4 blur, 20px rounded corners, translucent windows and shell surfaces (waybar, swaync, rofi, wlogout, kitty) with inset rim highlights and deeper shadows for a liquid-glass feel without needing Hyprland 0.56+ plugins.
- **Floating defaults** — utility windows (System Settings, KRunner, KWallet, KCalc, KClock, KDE Connect, KeePassXC, Telegram, pavucontrol, blueman, calculator, password/polkit prompts) and dialogs (Open/Save/Print/Properties/Confirm…) open floating and centered; everything else tiles. Add a `windowrule` with `match:class` + `float = on` for any extra app you want floating by default.
- **Built-in shortcut sheet** — `SUPER+/` opens a searchable rofi cheat sheet generated from `dist/hyprland/hypr/shortcuts.txt`.
- **Printable A5 cheat sheet** — [`docs/cheatsheet/atelier-espresso-shortcuts-a5.pdf`](docs/cheatsheet/atelier-espresso-shortcuts-a5.pdf) and a light **black & white print edition** [`docs/cheatsheet/atelier-espresso-shortcuts-a5-bw.pdf`](docs/cheatsheet/atelier-espresso-shortcuts-a5-bw.pdf) ([HTML sources](docs/cheatsheet/), rebuild both with `docs/cheatsheet/make-pdf.sh`).
- **KDE file associations in Dolphin** — sets `XDG_MENU_PREFIX=plasma-`, `XDG_DATA_DIRS`, and `XDG_CONFIG_DIRS` (and forwards them to systemd/dbus activation) so KDE's `ksycoca` finds Okular and the right default app for every file instead of showing an empty "Choose Application" dialog.
- **KDE autostart parity** — `~/.config/hypr/xdg-autostart.py` launches your `~/.config/autostart` apps (Syncthing Tray, Telegram, KeePassXC, v2rayN, FDM, KAlarm, …) at login; user entries override `/etc/xdg/autostart`, Plasma-only system components are skipped, and already-running apps are not duplicated.
- **Network menu & tray parity** — clicking the Waybar network icon opens a rofi NetworkManager menu (connect/disconnect Ethernet & Wi-Fi, switch networks, Wi-Fi toggle; right-click opens `nm-connection-editor`). `kded6`'s StatusNotifierWatcher module is disabled so Waybar owns the tray and SNI icons stay visible; `hyprland-doctor.sh` checks both.
- **KDE Wallet bridge** — `pam_kwallet_init` runs at Hyprland login and `xdg-desktop-portal` routes the Secret portal to KWallet, so Chromium-based apps (Chrome, Brave, Electron) keep their keyring-encrypted sessions and saved passwords when switching between Plasma and Hyprland.
- **Brave note** — if Brave started under Plasma, launch it with `--password-store=kwallet6` (or add that flag to its `.desktop` file) so it keeps reading `Brave Keys → Brave Safe Storage` from KWallet instead of falling back to the basic store.
- **VS Code / Electron note** — VS Code's safeStorage needs `--password-store=kwallet6` under Hyprland. Add it to the `.desktop` launcher and/or `"password-store": "kwallet6"` to `~/.vscode/argv.json` so it uses `Code Keys → Code Safe Storage` in KWallet instead of showing the "OS keyring couldn't be identified" dialog.

## Rollback

Every run of `./install.sh` saves a timestamped snapshot in `~/.local/share/atelier-espresso-backups/`.

```bash
./uninstall.sh
```

To restore a specific snapshot:
```bash
./uninstall.sh ~/.local/share/atelier-espresso-backups/<YYYYMMDD-HHMMSS>
```

### Testing another Hyprland theme

Before trying another dotfiles/theme, snapshot the Atelier Espresso Hyprland/shell configs:

```bash
./backup-hyprland.sh before-test
```

This saves `~/.config/{hypr,waybar,swaync,rofi,wlogout,kitty,fastfetch,cava,btop,xdg-desktop-portal}` under `~/.local/share/atelier-espresso-backups/hyprland-before-test-<timestamp>/` (plus a package list) and remembers it as the latest Hyprland snapshot.

Roll back at any time — even from another session or a TTY — with:

```bash
./restore-hyprland.sh
# or a specific snapshot:
./restore-hyprland.sh ~/.local/share/atelier-espresso-backups/hyprland-before-test-<timestamp>
```

The restore script wipes and restores those config dirs, stops leftover `ags`/`eww` shells, reloads Hyprland and restarts `xdg-desktop-portal`. **Plasma is still installed as a fallback:** if Hyprland won't start after a theme experiment, pick **Plasma (Wayland)** on the SDDM login screen (or switch to a TTY with `Ctrl+Alt+F3`) and run the restore script from there.

### Keeping KDE parity (prevent keyring / file-association / autostart issues)

`install-hyprland.sh` wires up the KDE integration points for you:

- `pam_kwallet_init` runs at login so `org.freedesktop.secrets` and the portal Secret interface are available.
- `portals.conf` routes the XDG Secret portal to KWallet (Chrome, Chromium & portal-based apps keep their keys).
- `xdg-autostart.py` launches your `~/.config/autostart` apps (KDE-written entries included).
- `XDG_MENU_PREFIX=plasma-`, `XDG_DATA_DIRS`, `XDG_CONFIG_DIRS` make Dolphin/kde-open find Okular and the right app for every file.
- `fix-electron-keyring.sh` adds `--password-store=kwallet6` to Electron/Chromium launchers (Brave, including installed Brave web-app shortcuts like Figma/YouTube, VS Code and its forks, Obsidian, OpenCode, Antigravity, Discord, …) and `"password-store": "kwallet6"` to VS Code-style `argv.json` files, so they read their existing KWallet keys instead of prompting about the OS keyring. Chrome/Chromium are left alone because they use the Secret portal.
- `hyprland-doctor.sh` checks all of the above (wallet bus name, portal Secret, XDG menu env, autostart hook, Electron flags, snapshots) and tells you what to fix.

If you install a new Electron/Chromium app and it asks for a keyring or logs you out, run `./hyprland-doctor.sh`, then `./fix-electron-keyring.sh`; for apps not in its list, launch them with `--password-store=kwallet6` (or add that flag to their `.desktop` file). Re-run `./hyprland-doctor.sh` after updates or when switching themes.

## Customize & Rebuild

Every color, radius, and font is defined in [`tokens.json`](tokens.json). `dist/` is prebuilt so users do not need to rebuild to install.

To regenerate `dist/` after editing tokens (requires `python3`, `rsvg-convert`, `imagemagick`, and `/usr/share/Kvantum/KvGnomeDark`):

```bash
python3 build.py --verify
./export-bundle.sh
```

## License & Credits

- Theme suite: [MIT](LICENSE)
- Status & tray glyphs: [Phosphor Icons](https://phosphoricons.com/) (`light` weight, [MIT](vendor/phosphor-light/LICENSE))
