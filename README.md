# Atelier Espresso — KDE Plasma 6 Theme Suite

Editorial Dark Espresso (`#12100E`) desktop suite with **Antique Brass (`#C8A46B`)** active window frames, **Muted Sage (`#8FA68B`)** accents, **Smoked Espresso Glass** chrome, **Sculpted Editorial Dots** window controls, tonal active/inactive titlebars, subtle KWin `Dim Inactive` (14%), bundled **Plus Jakarta Sans** typography, custom brass-tinted folder icons, and a 4K architectural smoked-glass wallpaper.

Zero `sudo` required. Preserves your Plasma panel applets, KZones tiling layouts, KWin kinetic effects, and titlebar button order.

## Install on This Machine or Home Machine

### Option A — Tarball (`atelier-espresso-kde-v1.0.0.tar.gz`)
```bash
tar -xzf atelier-espresso-kde-v1.0.0.tar.gz
cd atelier-espresso-kde
./install.sh --apply
```

### Option B — Git Clone
```bash
git clone <your-repo-url> atelier-espresso-kde
cd atelier-espresso-kde
./install.sh --apply
```

### Install Flags
- `--apply` (default): Back up current state, install files, and apply live.
- `--install-only`: Back up and install into KDE System Settings without switching live.
- `--no-wallpaper`: Keep current wallpaper.
- `--no-fonts`: Skip installing/setting `Plus Jakarta Sans`.

> **Home machine note:** If Kvantum is not installed on your Home machine yet, install it once with `sudo apt install qt6-style-kvantum`.

## Rollback

Every run of `install.sh` saves a timestamped snapshot in `~/.local/share/atelier-espresso-backups/`.

```bash
./uninstall.sh
```

Or pass a specific snapshot path:

```bash
./uninstall.sh ~/.local/share/atelier-espresso-backups/<YYYYMMDD-HHMMSS>
```

## Rebuild & Export Bundle

All colors, radii, and font tokens live in `tokens.json`.

```bash
python3 build.py --verify
./export-bundle.sh
```
