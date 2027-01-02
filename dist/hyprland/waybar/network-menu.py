#!/usr/bin/env python3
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
