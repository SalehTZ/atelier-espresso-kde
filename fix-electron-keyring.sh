#!/usr/bin/env python3
"""Make Electron / Chromium apps use KWallet6 under Hyprland.

Hyprland is not a recognized desktop environment for Chromium's OSCrypt /
Electron safeStorage, so apps fall back to asking for a keyring or using weak
encryption.  Adding --password-store=kwallet6 (and "password-store": "kwallet6"
to VS Code-style argv.json files) makes them read the existing KDE Wallet keys
(Brave Keys, Code Keys, obsidian Keys, OpenCode Keys, ...) again.

Chrome/Chromium are intentionally NOT touched: they use the XDG Secret portal,
which portals.conf + pam_kwallet_init already route to KWallet.
Safe to re-run; only files that are missing the flag are changed.
"""
from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

HOME = Path.home()
USER_APPS = HOME / ".local/share/applications"
SYS_APPS = Path("/usr/share/applications")
FLAG = "--password-store=kwallet6"

NAME_RE = re.compile(
    r"^(?:"
    r"brave-browser|"
    r"code|code-insiders|code-url-handler|code-insiders-url-handler|"
    r"discord|discord-canary|"
    r"devin-desktop|devin-desktop-url-handler|"
    r"obsidian.*|opencode.*|antigravity.*|"
    r"cursor|cursor-url-handler|windsurf|windsurf-url-handler"
    r")\.desktop$"
)


def patch_desktop(text: str) -> tuple[str, bool]:
    out: list[str] = []
    changed = False
    for line in text.splitlines(keepends=True):
        if line.startswith("Exec=") and FLAG not in line:
            body = line[len("Exec="):]
            match = re.search(r"(?<!\S)%[a-zA-Z]", body)
            if match:
                idx = match.start()
                body = body[:idx].rstrip() + " " + FLAG + " " + body[idx:]
            else:
                body = body.rstrip("\n") + " " + FLAG + "\n"
            line = "Exec=" + body
            changed = True
        out.append(line)
    return "".join(out), changed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="only report files that would change")
    args = parser.parse_args()
    prefix = "[would patch]" if args.dry_run else "[patched]"

    names: set[str] = set()
    for directory in (USER_APPS, SYS_APPS):
        if directory.is_dir():
            for f in directory.glob("*.desktop"):
                if NAME_RE.match(f.name) or re.match(r"^brave-.*\.desktop$", f.name):
                    names.add(f.name)

    USER_APPS.mkdir(parents=True, exist_ok=True)
    changed_any = False
    for name in sorted(names):
        user_file = USER_APPS / name
        sys_file = SYS_APPS / name
        if user_file.exists():
            text = user_file.read_text(encoding="utf-8", errors="replace")
            new_text, changed = patch_desktop(text)
            if not changed:
                continue
            print(f"{prefix} {user_file}")
            changed_any = True
            if not args.dry_run:
                user_file.write_text(new_text, encoding="utf-8")
        elif sys_file.exists():
            text = sys_file.read_text(encoding="utf-8", errors="replace")
            new_text, changed = patch_desktop(text)
            if not changed:
                continue
            print(f"{prefix} {user_file} (from {sys_file})")
            changed_any = True
            if not args.dry_run:
                shutil.copy2(sys_file, user_file)
                user_file.write_text(new_text, encoding="utf-8")

    for argv in sorted(HOME.glob(".*/argv.json")):
        try:
            text = argv.read_text(encoding="utf-8")
        except OSError:
            continue
        if '"password-store"' in text:
            continue
        brace = text.find("{")
        if brace < 0:
            continue
        new_text = text[: brace + 1] + '\n\t"password-store": "kwallet6",' + text[brace + 1:]
        print(f"{prefix} {argv}")
        changed_any = True
        if not args.dry_run:
            argv.write_text(new_text, encoding="utf-8")

    if not changed_any:
        print("[ok] All Electron/VS Code launchers already use KWallet6.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
