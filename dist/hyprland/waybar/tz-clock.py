#!/usr/bin/env python3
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

    return {"text": text, "tooltip": "\n".join(lines), "class": label.lower()}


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
