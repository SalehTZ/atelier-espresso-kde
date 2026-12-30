#!/usr/bin/env python3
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
            fh.write(f"{time.strftime('%H:%M:%S')} {msg}\n")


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
    raw = raw.replace("%%", "\x00")
    raw = re.sub(r"%[fFuUdDnNickvm]", "", raw)
    raw = raw.replace("\x00", "%")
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
        for token in raw.decode("utf-8", "ignore").split("\0"):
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
