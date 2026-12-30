#!/usr/bin/env python3
"""Deterministic generator for the Atelier Espresso KDE Plasma 6.6.7 theme suite.

Reads design tokens from tokens.json and builds the self-contained dist/ package.
Usage:
    python3 build.py            # Build all dist/ assets and preview sheet
    python3 build.py --verify   # Build + validate XML, required IDs, and rsvg-convert render
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"
TOKENS_PATH = ROOT / "tokens.json"
KV_SOURCE_DIR = Path("/usr/share/Kvantum/KvGnomeDark")


def load_tokens() -> dict:
    with TOKENS_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def rgb_str(h: str) -> str:
    r, g, b = hex_to_rgb(h)
    return f"{r},{g},{b}"


def mix_hex(a: str, b: str, t: float) -> str:
    ar, ag, ab = hex_to_rgb(a)
    br, bg, bb = hex_to_rgb(b)
    r = round(ar + (br - ar) * t)
    g = round(ag + (bg - ag) * t)
    bl = round(ab + (bb - ab) * t)
    return f"#{r:02x}{g:02x}{bl:02x}"


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_svgz(path: Path, svg: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wb", compresslevel=9) as gz:
        gz.write(svg.encode("utf-8"))


# ---------------------------------------------------------------------------
# 1. Color Scheme (.colors) & Konsole (.colorscheme)
# ---------------------------------------------------------------------------

def make_color_scheme(t: dict) -> str:
    c = t["colors"]
    bg = c["bg"]
    bd = c["border"]
    fg = c["fg"]
    ac = c["accent"]
    sm = c["semantic"]
    name = t["meta"]["name"]
    tid = t["meta"]["id"]

    # Deep muted brass hover / inactive tints
    deco_hover = ac["brassHover"]
    sel_bg = ac["brass"]
    sel_alt = ac["brassPressed"]
    inact_sel = ac["brassSoft"]

    return f"""[ColorEffects:Disabled]
Color={rgb_str(bg["surface"])}
ColorAmount=0.05
ColorEffect=0
ContrastAmount=0.65
ContrastEffect=1
IntensityAmount=0.10
IntensityEffect=2

[ColorEffects:Inactive]
ChangeSelectionColor=true
Color={rgb_str(bg["void"])}
ColorAmount=0.06
ColorEffect=2
ContrastAmount=0.10
ContrastEffect=2
Enable=true
IntensityAmount=0
IntensityEffect=0

[Colors:Button]
BackgroundAlternate={rgb_str(bg["surfaceHover"])}
BackgroundNormal={rgb_str(bg["surface"])}
DecorationFocus={rgb_str(ac["brass"])}
DecorationHover={rgb_str(deco_hover)}
ForegroundActive={rgb_str(ac["brass"])}
ForegroundInactive={rgb_str(fg["inactive"])}
ForegroundLink={rgb_str(sm["link"])}
ForegroundNegative={rgb_str(sm["terracotta"])}
ForegroundNeutral={rgb_str(sm["ochre"])}
ForegroundNormal={rgb_str(fg["primary"])}
ForegroundPositive={rgb_str(sm["sage"])}
ForegroundVisited={rgb_str(sm["visited"])}

[Colors:Complementary]
BackgroundAlternate={rgb_str(bg["canvas"])}
BackgroundNormal={rgb_str(bg["void"])}
DecorationFocus={rgb_str(ac["brass"])}
DecorationHover={rgb_str(deco_hover)}
ForegroundActive={rgb_str(ac["brass"])}
ForegroundInactive={rgb_str(fg["inactive"])}
ForegroundLink={rgb_str(sm["link"])}
ForegroundNegative={rgb_str(sm["terracotta"])}
ForegroundNeutral={rgb_str(sm["ochre"])}
ForegroundNormal={rgb_str(fg["primary"])}
ForegroundPositive={rgb_str(sm["sage"])}
ForegroundVisited={rgb_str(sm["visited"])}

[Colors:Header]
BackgroundAlternate={rgb_str(bg["surface"])}
BackgroundNormal={rgb_str(bg["titleActive"])}
DecorationFocus={rgb_str(ac["brass"])}
DecorationHover={rgb_str(deco_hover)}
ForegroundActive={rgb_str(ac["brass"])}
ForegroundInactive={rgb_str(fg["inactive"])}
ForegroundLink={rgb_str(sm["link"])}
ForegroundNegative={rgb_str(sm["terracotta"])}
ForegroundNeutral={rgb_str(sm["ochre"])}
ForegroundNormal={rgb_str(fg["primary"])}
ForegroundPositive={rgb_str(sm["sage"])}
ForegroundVisited={rgb_str(sm["visited"])}

[Colors:Header][Inactive]
BackgroundAlternate={rgb_str(bg["titleInactive"])}
BackgroundNormal={rgb_str(bg["titleInactive"])}
DecorationFocus={rgb_str(ac["brassMuted"])}
DecorationHover={rgb_str(ac["brassMuted"])}
ForegroundActive={rgb_str(fg["inactive"])}
ForegroundInactive={rgb_str(fg["muted"])}
ForegroundLink={rgb_str(sm["link"])}
ForegroundNegative={rgb_str(sm["terracotta"])}
ForegroundNeutral={rgb_str(sm["ochre"])}
ForegroundNormal={rgb_str(fg["titleInactive"])}
ForegroundPositive={rgb_str(sm["sage"])}
ForegroundVisited={rgb_str(sm["visited"])}

[Colors:Selection]
BackgroundAlternate={rgb_str(sel_alt)}
BackgroundNormal={rgb_str(sel_bg)}
DecorationFocus={rgb_str(ac["brassHover"])}
DecorationHover={rgb_str(ac["brassHover"])}
ForegroundActive={rgb_str(fg["onAccent"])}
ForegroundInactive={rgb_str(fg["onAccent"])}
ForegroundLink={rgb_str(bg["void"])}
ForegroundNegative={rgb_str(sm["terracotta"])}
ForegroundNeutral={rgb_str(bg["void"])}
ForegroundNormal={rgb_str(fg["onAccent"])}
ForegroundPositive={rgb_str(sm["sage"])}
ForegroundVisited={rgb_str(bg["surfaceActive"])}

[Colors:Tooltip]
BackgroundAlternate={rgb_str(bg["surface"])}
BackgroundNormal={rgb_str(bg["glassMenu"])}
DecorationFocus={rgb_str(ac["brass"])}
DecorationHover={rgb_str(deco_hover)}
ForegroundActive={rgb_str(ac["brass"])}
ForegroundInactive={rgb_str(fg["inactive"])}
ForegroundLink={rgb_str(sm["link"])}
ForegroundNegative={rgb_str(sm["terracotta"])}
ForegroundNeutral={rgb_str(sm["ochre"])}
ForegroundNormal={rgb_str(fg["primary"])}
ForegroundPositive={rgb_str(sm["sage"])}
ForegroundVisited={rgb_str(sm["visited"])}

[Colors:View]
BackgroundAlternate={rgb_str(bg["canvasAlt"])}
BackgroundNormal={rgb_str(bg["canvas"])}
DecorationFocus={rgb_str(ac["brass"])}
DecorationHover={rgb_str(deco_hover)}
ForegroundActive={rgb_str(ac["brass"])}
ForegroundInactive={rgb_str(fg["inactive"])}
ForegroundLink={rgb_str(sm["link"])}
ForegroundNegative={rgb_str(sm["terracotta"])}
ForegroundNeutral={rgb_str(sm["ochre"])}
ForegroundNormal={rgb_str(fg["primary"])}
ForegroundPositive={rgb_str(sm["sage"])}
ForegroundVisited={rgb_str(sm["visited"])}

[Colors:Window]
BackgroundAlternate={rgb_str(bg["surface"])}
BackgroundNormal={rgb_str(bg["canvas"])}
DecorationFocus={rgb_str(ac["brass"])}
DecorationHover={rgb_str(deco_hover)}
ForegroundActive={rgb_str(ac["brass"])}
ForegroundInactive={rgb_str(fg["inactive"])}
ForegroundLink={rgb_str(sm["link"])}
ForegroundNegative={rgb_str(sm["terracotta"])}
ForegroundNeutral={rgb_str(sm["ochre"])}
ForegroundNormal={rgb_str(fg["primary"])}
ForegroundPositive={rgb_str(sm["sage"])}
ForegroundVisited={rgb_str(sm["visited"])}

[General]
ColorScheme={tid}
Name={name}
shadeSortColumn=true

[KDE]
contrast=4

[WM]
activeBackground={rgb_str(bg["titleActive"])}
activeBlend={rgb_str(ac["brass"])}
activeForeground={rgb_str(fg["primary"])}
inactiveBackground={rgb_str(bg["titleInactive"])}
inactiveBlend={rgb_str(bd["subtle"])}
inactiveForeground={rgb_str(fg["titleInactive"])}
frame={rgb_str(ac["brass"])}
inactiveFrame={rgb_str(bd["outer"])}
"""


def make_konsole_scheme(t: dict) -> str:
    c = t["colors"]
    term = c["terminal"]
    bg = c["bg"]
    fg = c["fg"]
    ac = c["accent"]

    def entry(section: str, hexval: str) -> str:
        return f"[{section}]\nColor={rgb_str(hexval)}\n"

    blocks = [
        entry("Background", bg["canvas"]),
        entry("BackgroundFaint", bg["void"]),
        entry("BackgroundIntense", bg["canvasAlt"]),
        entry("Foreground", fg["primary"]),
        entry("ForegroundFaint", fg["inactive"]),
        entry("ForegroundIntense", "#F8F3EB"),
        entry("Color0", term["black"]),
        entry("Color0Faint", bg["surface"]),
        entry("Color0Intense", term["brightBlack"]),
        entry("Color1", term["red"]),
        entry("Color1Faint", mix_hex(term["red"], bg["canvas"], 0.35)),
        entry("Color1Intense", term["brightRed"]),
        entry("Color2", term["green"]),
        entry("Color2Faint", mix_hex(term["green"], bg["canvas"], 0.35)),
        entry("Color2Intense", term["brightGreen"]),
        entry("Color3", term["yellow"]),
        entry("Color3Faint", mix_hex(term["yellow"], bg["canvas"], 0.35)),
        entry("Color3Intense", term["brightYellow"]),
        entry("Color4", term["blue"]),
        entry("Color4Faint", mix_hex(term["blue"], bg["canvas"], 0.35)),
        entry("Color4Intense", term["brightBlue"]),
        entry("Color5", term["magenta"]),
        entry("Color5Faint", mix_hex(term["magenta"], bg["canvas"], 0.35)),
        entry("Color5Intense", term["brightMagenta"]),
        entry("Color6", term["cyan"]),
        entry("Color6Faint", mix_hex(term["cyan"], bg["canvas"], 0.35)),
        entry("Color6Intense", term["brightCyan"]),
        entry("Color7", term["white"]),
        entry("Color7Faint", fg["inactive"]),
        entry("Color7Intense", term["brightWhite"]),
        f"[General]\nAnchor=0.5,0.5\nBlur=false\nColorRandomization=false\nDescription={t['meta']['name']}\nFillStyle=Tile\nOpacity=1\nWallpaper=\nWallpaperFlipType=NoFlip\nWallpaperOpacity=1\n",
        f"[Cursor]\nColor={rgb_str(ac['brass'])}\n",
    ]
    return "\n".join(blocks)


# ---------------------------------------------------------------------------
# 2. Plasma 6 Desktop Style SVGs
# ---------------------------------------------------------------------------

def _color_scheme_style(t: dict) -> str:
    fg = t["colors"]["fg"]
    bg = t["colors"]["bg"]
    ac = t["colors"]["accent"]
    sm = t["colors"]["semantic"]
    return f"""<style id="current-color-scheme" type="text/css">
      .ColorScheme-Text {{ color:{fg['primary']}; }}
      .ColorScheme-Background {{ color:{bg['canvas']}; }}
      .ColorScheme-Highlight {{ color:{ac['brass']}; }}
      .ColorScheme-ButtonText {{ color:{fg['primary']}; }}
      .ColorScheme-ButtonBackground {{ color:{bg['surface']}; }}
      .ColorScheme-ButtonHover {{ color:{ac['brassHover']}; }}
      .ColorScheme-ButtonFocus {{ color:{ac['brass']}; }}
      .ColorScheme-PositiveText {{ color:{sm['sage']}; }}
      .ColorScheme-NeutralText {{ color:{sm['ochre']}; }}
      .ColorScheme-NegativeText {{ color:{sm['terracotta']}; }}
      .ColorScheme-ViewBackground {{ color:{bg['canvas']}; }}
      .ColorScheme-ViewText {{ color:{fg['primary']}; }}
      .ColorScheme-HeaderText {{ color:{fg['primary']}; }}
      .ColorScheme-HeaderBackground {{ color:{bg['canvas']}; }}
    </style>"""


def make_glass_panel_svg(
    t: dict,
    fill_hex: str,
    fill_opacity: float,
    radius: int = 14,
    include_thick: bool = True,
    margin: int = 6,
    shadow_size: int = 12,
    border_opacity: float = 0.11,
    highlight_opacity: float = 0.12,
) -> str:
    """Build a crisp Plasma 6 9-slice panel/dialog/tooltip SVG with double-bezel hairlines and soft shadows."""
    bd = t["colors"]["border"]
    r = radius
    # Central tile is 32x32 so edges stay roomy and corners never pinch
    cw = 32
    ch = 32
    # Main body starts at (ox, oy)
    ox = shadow_size
    oy = shadow_size
    bw = r + cw + r
    bh = r + ch + r
    # Mask offset to the right of main + shadow
    mx = ox + bw + shadow_size + 12
    total_w = mx + bw + 4
    total_h = oy + bh + shadow_size + (44 if include_thick else 4)

    outer_stroke = bd["glassOuterHex"]
    inner_hl = bd["innerHighlightHex"]

    # Corner helper path inside local r x r box (top-left quadrant)
    def tl_outer_arc(rad: float, inset: float = 0.0) -> str:
        rr = max(1.0, rad - inset)
        return f"M {inset:.2f},{rad:.2f} A {rr:.2f},{rr:.2f} 0 0 1 {rad:.2f},{inset:.2f}"

    def corner_fill(corner: str) -> str:
        if corner == "tl":
            return f"M 0,{r} A {r},{r} 0 0 1 {r},0 L {r},{r} Z"
        if corner == "tr":
            return f"M 0,0 A {r},{r} 0 0 1 {r},{r} L 0,{r} Z"
        if corner == "br":
            return f"M {r},0 A {r},{r} 0 0 1 0,{r} L 0,0 Z"
        return f"M {r},{r} A {r},{r} 0 0 1 0,0 L {r},0 Z"

    def corner_outer_stroke(corner: str) -> str:
        ins = 0.5
        rr = r - ins
        if corner == "tl":
            return f"M {ins:.2f},{r} A {rr:.2f},{rr:.2f} 0 0 1 {r},{ins:.2f}"
        if corner == "tr":
            return f"M 0,{ins:.2f} A {rr:.2f},{rr:.2f} 0 0 1 {r - ins:.2f},{r}"
        if corner == "br":
            return f"M {r - ins:.2f},0 A {rr:.2f},{rr:.2f} 0 0 1 0,{r - ins:.2f}"
        return f"M {r},{r - ins:.2f} A {rr:.2f},{rr:.2f} 0 0 1 {ins:.2f},0"

    thick_block = ""
    if include_thick:
        ty = oy + bh + shadow_size + 8
        thick_block = f"""
  <rect id="thick-center" x="16" y="{ty}" width="24" height="24" fill="none" stroke="none"/>
  <rect id="thick-hint-top-margin" x="26" y="{ty - 6}" width="4" height="8" fill="#800080" opacity="0"/>
  <rect id="thick-hint-bottom-margin" x="26" y="{ty + 22}" width="4" height="8" fill="#800080" opacity="0"/>
  <rect id="thick-hint-left-margin" x="8" y="{ty + 10}" width="8" height="4" fill="#800080" opacity="0"/>
  <rect id="thick-hint-right-margin" x="40" y="{ty + 10}" width="8" height="4" fill="#800080" opacity="0"/>"""

    shadow_r = shadow_size + r
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}">
  <defs>
    {_color_scheme_style(t)}
    <linearGradient id="sg-top" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0" stop-color="#050403" stop-opacity="0.34"/>
      <stop offset="0.35" stop-color="#050403" stop-opacity="0.16"/>
      <stop offset="0.72" stop-color="#050403" stop-opacity="0.05"/>
      <stop offset="1" stop-color="#050403" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="sg-bottom" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#050403" stop-opacity="0.42"/>
      <stop offset="0.35" stop-color="#050403" stop-opacity="0.19"/>
      <stop offset="0.72" stop-color="#050403" stop-opacity="0.06"/>
      <stop offset="1" stop-color="#050403" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="sg-left" x1="1" y1="0" x2="0" y2="0">
      <stop offset="0" stop-color="#050403" stop-opacity="0.32"/>
      <stop offset="0.38" stop-color="#050403" stop-opacity="0.14"/>
      <stop offset="0.75" stop-color="#050403" stop-opacity="0.04"/>
      <stop offset="1" stop-color="#050403" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="sg-right" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#050403" stop-opacity="0.32"/>
      <stop offset="0.38" stop-color="#050403" stop-opacity="0.14"/>
      <stop offset="0.75" stop-color="#050403" stop-opacity="0.04"/>
      <stop offset="1" stop-color="#050403" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="sg-tl" cx="1" cy="1" r="1">
      <stop offset="{r / shadow_r:.3f}" stop-color="#050403" stop-opacity="0.34"/>
      <stop offset="{(r + shadow_size * 0.4) / shadow_r:.3f}" stop-color="#050403" stop-opacity="0.14"/>
      <stop offset="1" stop-color="#050403" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="sg-tr" cx="0" cy="1" r="1">
      <stop offset="{r / shadow_r:.3f}" stop-color="#050403" stop-opacity="0.34"/>
      <stop offset="{(r + shadow_size * 0.4) / shadow_r:.3f}" stop-color="#050403" stop-opacity="0.14"/>
      <stop offset="1" stop-color="#050403" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="sg-br" cx="0" cy="0" r="1">
      <stop offset="{r / shadow_r:.3f}" stop-color="#050403" stop-opacity="0.40"/>
      <stop offset="{(r + shadow_size * 0.4) / shadow_r:.3f}" stop-color="#050403" stop-opacity="0.17"/>
      <stop offset="1" stop-color="#050403" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="sg-bl" cx="1" cy="0" r="1">
      <stop offset="{r / shadow_r:.3f}" stop-color="#050403" stop-opacity="0.40"/>
      <stop offset="{(r + shadow_size * 0.4) / shadow_r:.3f}" stop-color="#050403" stop-opacity="0.17"/>
      <stop offset="1" stop-color="#050403" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <rect id="hint-tile-center" x="0" y="0" width="2" height="2" fill="#800080" opacity="0"/>

  <!-- Soft diffused outer ambient shadow -->
  <g id="shadow-center" transform="translate({ox + r},{oy + r})">
    <rect width="{cw}" height="{ch}" fill="none"/>
  </g>
  <g id="shadow-top" transform="translate({ox + r},0)">
    <rect width="{cw}" height="{shadow_size}" fill="url(#sg-top)"/>
    <rect y="{shadow_size}" width="{cw}" height="{r}" fill="none"/>
  </g>
  <g id="shadow-bottom" transform="translate({ox + r},{oy + r + ch})">
    <rect y="{r}" width="{cw}" height="{shadow_size}" fill="url(#sg-bottom)"/>
    <rect width="{cw}" height="{r}" fill="none"/>
  </g>
  <g id="shadow-left" transform="translate(0,{oy + r})">
    <rect width="{shadow_size}" height="{ch}" fill="url(#sg-left)"/>
    <rect x="{shadow_size}" width="{r}" height="{ch}" fill="none"/>
  </g>
  <g id="shadow-right" transform="translate({ox + r + cw},{oy + r})">
    <rect x="{r}" width="{shadow_size}" height="{ch}" fill="url(#sg-right)"/>
    <rect width="{r}" height="{ch}" fill="none"/>
  </g>
  <g id="shadow-topleft" transform="translate(0,0)">
    <path d="M 0,0 L {shadow_r},0 L {shadow_r},{shadow_size} A {r},{r} 0 0 0 {shadow_size},{shadow_r} L 0,{shadow_r} Z" fill="url(#sg-tl)"/>
  </g>
  <g id="shadow-topright" transform="translate({ox + r + cw},0)">
    <path d="M 0,0 L {shadow_r},0 L {shadow_r},{shadow_r} L {r},{shadow_r} A {r},{r} 0 0 0 0,{shadow_size} Z" fill="url(#sg-tr)"/>
  </g>
  <g id="shadow-bottomright" transform="translate({ox + r + cw},{oy + r + ch})">
    <path d="M {r},0 L {shadow_r},0 L {shadow_r},{shadow_r} L 0,{shadow_r} L 0,{r} A {r},{r} 0 0 0 {r},0 Z" fill="url(#sg-br)"/>
  </g>
  <g id="shadow-bottomleft" transform="translate(0,{oy + r + ch})">
    <path d="M 0,0 L {shadow_size},0 A {r},{r} 0 0 0 {shadow_r},{r} L {shadow_r},{shadow_r} L 0,{shadow_r} Z" fill="url(#sg-bl)"/>
  </g>

  <!-- Shadow margin hints -->
  <rect id="shadow-hint-top-margin" x="{ox + r + cw // 2 - 1}" y="0" width="2" height="{shadow_size}" fill="#ff00ff" opacity="0"/>
  <rect id="shadow-hint-bottom-margin" x="{ox + r + cw // 2 - 1}" y="{oy + bh}" width="2" height="{shadow_size}" fill="#ff00ff" opacity="0"/>
  <rect id="shadow-hint-left-margin" x="0" y="{oy + r + ch // 2 - 1}" width="{shadow_size}" height="2" fill="#ff00ff" opacity="0"/>
  <rect id="shadow-hint-right-margin" x="{ox + bw}" y="{oy + r + ch // 2 - 1}" width="{shadow_size}" height="2" fill="#ff00ff" opacity="0"/>
  <rect id="shadow-hint-top-inset" x="{ox + r + cw // 2 + 2}" y="0" width="2" height="{shadow_size}" fill="#00ffff" opacity="0"/>
  <rect id="shadow-hint-bottom-inset" x="{ox + r + cw // 2 + 2}" y="{oy + bh}" width="2" height="{shadow_size}" fill="#00ffff" opacity="0"/>
  <rect id="shadow-hint-left-inset" x="0" y="{oy + r + ch // 2 + 2}" width="{shadow_size}" height="2" fill="#00ffff" opacity="0"/>
  <rect id="shadow-hint-right-inset" x="{ox + bw}" y="{oy + r + ch // 2 + 2}" width="{shadow_size}" height="2" fill="#00ffff" opacity="0"/>

  <!-- Main Double-Bezel Smoked Espresso Surface (continuous seamless 1px perimeter hairline) -->
  <g id="center" transform="translate({ox + r},{oy + r})">
    <rect width="{cw}" height="{ch}" fill="{fill_hex}" fill-opacity="{fill_opacity}"/>
  </g>
  <g id="top" transform="translate({ox + r},{oy})">
    <rect width="{cw}" height="{r}" fill="{fill_hex}" fill-opacity="{fill_opacity}"/>
    <rect width="{cw}" height="1" fill="{outer_stroke}" fill-opacity="{border_opacity}"/>
  </g>
  <g id="bottom" transform="translate({ox + r},{oy + r + ch})">
    <rect width="{cw}" height="{r}" fill="{fill_hex}" fill-opacity="{fill_opacity}"/>
    <rect y="{r - 1}" width="{cw}" height="1" fill="{outer_stroke}" fill-opacity="{border_opacity}"/>
  </g>
  <g id="left" transform="translate({ox},{oy + r})">
    <rect width="{r}" height="{ch}" fill="{fill_hex}" fill-opacity="{fill_opacity}"/>
    <rect width="1" height="{ch}" fill="{outer_stroke}" fill-opacity="{border_opacity}"/>
  </g>
  <g id="right" transform="translate({ox + r + cw},{oy + r})">
    <rect width="{r}" height="{ch}" fill="{fill_hex}" fill-opacity="{fill_opacity}"/>
    <rect x="{r - 1}" width="1" height="{ch}" fill="{outer_stroke}" fill-opacity="{border_opacity}"/>
  </g>
  <g id="topleft" transform="translate({ox},{oy})">
    <path d="{corner_fill('tl')}" fill="{fill_hex}" fill-opacity="{fill_opacity}"/>
    <path d="{corner_outer_stroke('tl')}" fill="none" stroke="{outer_stroke}" stroke-opacity="{border_opacity}" stroke-width="1"/>
  </g>
  <g id="topright" transform="translate({ox + r + cw},{oy})">
    <path d="{corner_fill('tr')}" fill="{fill_hex}" fill-opacity="{fill_opacity}"/>
    <path d="{corner_outer_stroke('tr')}" fill="none" stroke="{outer_stroke}" stroke-opacity="{border_opacity}" stroke-width="1"/>
  </g>
  <g id="bottomright" transform="translate({ox + r + cw},{oy + r + ch})">
    <path d="{corner_fill('br')}" fill="{fill_hex}" fill-opacity="{fill_opacity}"/>
    <path d="{corner_outer_stroke('br')}" fill="none" stroke="{outer_stroke}" stroke-opacity="{border_opacity}" stroke-width="1"/>
  </g>
  <g id="bottomleft" transform="translate({ox},{oy + r + ch})">
    <path d="{corner_fill('bl')}" fill="{fill_hex}" fill-opacity="{fill_opacity}"/>
    <path d="{corner_outer_stroke('bl')}" fill="none" stroke="{outer_stroke}" stroke-opacity="{border_opacity}" stroke-width="1"/>
  </g>

  <!-- Content margins & insets -->
  <rect id="hint-top-margin" x="{ox + r + cw // 2 - 1}" y="{oy}" width="2" height="{margin}" fill="#00ff00" opacity="0"/>
  <rect id="hint-bottom-margin" x="{ox + r + cw // 2 - 1}" y="{oy + bh - margin}" width="2" height="{margin}" fill="#00ff00" opacity="0"/>
  <rect id="hint-left-margin" x="{ox}" y="{oy + r + ch // 2 - 1}" width="{margin}" height="2" fill="#00ff00" opacity="0"/>
  <rect id="hint-right-margin" x="{ox + bw - margin}" y="{oy + r + ch // 2 - 1}" width="{margin}" height="2" fill="#00ff00" opacity="0"/>
  <rect id="hint-top-inset" x="{ox + r + cw // 2 + 2}" y="{oy}" width="2" height="1" fill="#0000ff" opacity="0"/>
  <rect id="hint-bottom-inset" x="{ox + r + cw // 2 + 2}" y="{oy + bh - 1}" width="2" height="1" fill="#0000ff" opacity="0"/>
  <rect id="hint-left-inset" x="{ox}" y="{oy + r + ch // 2 + 2}" width="1" height="2" fill="#0000ff" opacity="0"/>
  <rect id="hint-right-inset" x="{ox + bw - 1}" y="{oy + r + ch // 2 + 2}" width="1" height="2" fill="#0000ff" opacity="0"/>

  <!-- Blur mask (exact rounded silhouette) -->
  <rect id="mask-center" x="{mx + r}" y="{oy + r}" width="{cw}" height="{ch}" fill="#000000"/>
  <rect id="mask-top" x="{mx + r}" y="{oy}" width="{cw}" height="{r}" fill="#000000"/>
  <rect id="mask-bottom" x="{mx + r}" y="{oy + r + ch}" width="{cw}" height="{r}" fill="#000000"/>
  <rect id="mask-left" x="{mx}" y="{oy + r}" width="{r}" height="{ch}" fill="#000000"/>
  <rect id="mask-right" x="{mx + r + cw}" y="{oy + r}" width="{r}" height="{ch}" fill="#000000"/>
  <path id="mask-topleft" d="M {mx},{oy + r} A {r},{r} 0 0 1 {mx + r},{oy} L {mx + r},{oy + r} Z" fill="#000000"/>
  <path id="mask-topright" d="M {mx + r + cw},{oy} A {r},{r} 0 0 1 {mx + bw},{oy + r} L {mx + r + cw},{oy + r} Z" fill="#000000"/>
  <path id="mask-bottomright" d="M {mx + bw},{oy + r + ch} A {r},{r} 0 0 1 {mx + r + cw},{oy + bh} L {mx + r + cw},{oy + r + ch} Z" fill="#000000"/>
  <path id="mask-bottomleft" d="M {mx + r},{oy + bh} A {r},{r} 0 0 1 {mx},{oy + r + ch} L {mx + r},{oy + r + ch} Z" fill="#000000"/>
{thick_block}
</svg>
"""
    return svg


def _rounded_9slice_group(prefix: str, x: int, y: int, cw: int, ch: int, r: int,
                          fill: str, fill_op: float, stroke: str = "none", stroke_op: float = 0.0,
                          accent_bar: tuple[str, str, int] | None = None) -> str:
    """Emit a 9-slice rounded widget group. accent_bar=(edge, color, thickness) where edge in ('bottom','top','left','right','none')."""
    edge, bar_color, bar_h = accent_bar if accent_bar else ("none", "#000000", 0)

    def stroke_el(d: str) -> str:
        if stroke == "none" or stroke_op <= 0:
            return ""
        return f'<path d="{d}" fill="none" stroke="{stroke}" stroke-opacity="{stroke_op}" stroke-width="1"/>'

    bar_center = ""
    if edge == "bottom":
        bar_center = f'<rect x="0" y="{r - bar_h}" width="{cw}" height="{bar_h}" rx="{bar_h / 2:.1f}" fill="{bar_color}"/>'
    elif edge == "top":
        bar_center = f'<rect x="0" y="0" width="{cw}" height="{bar_h}" rx="{bar_h / 2:.1f}" fill="{bar_color}"/>'
    elif edge == "left":
        bar_center = f'<rect x="0" y="0" width="{bar_h}" height="{ch}" rx="{bar_h / 2:.1f}" fill="{bar_color}"/>'
    elif edge == "right":
        bar_center = f'<rect x="{r - bar_h}" y="0" width="{bar_h}" height="{ch}" rx="{bar_h / 2:.1f}" fill="{bar_color}"/>'

    # Edge rects with bar placed inside corresponding edge slice
    top_bar = bar_center if edge == "top" else ""
    bot_bar = bar_center if edge == "bottom" else ""
    left_bar = bar_center if edge == "left" else ""
    right_bar = bar_center if edge == "right" else ""

    return f"""  <g id="{prefix}-center" transform="translate({x + r},{y + r})"><rect width="{cw}" height="{ch}" fill="{fill}" fill-opacity="{fill_op}"/></g>
  <g id="{prefix}-top" transform="translate({x + r},{y})"><rect width="{cw}" height="{r}" fill="{fill}" fill-opacity="{fill_op}"/>{stroke_el(f'M 0,0.5 L {cw},0.5')}{top_bar}</g>
  <g id="{prefix}-bottom" transform="translate({x + r},{y + r + ch})"><rect width="{cw}" height="{r}" fill="{fill}" fill-opacity="{fill_op}"/>{stroke_el(f'M 0,{r - 0.5} L {cw},{r - 0.5}')}{bot_bar}</g>
  <g id="{prefix}-left" transform="translate({x},{y + r})"><rect width="{r}" height="{ch}" fill="{fill}" fill-opacity="{fill_op}"/>{stroke_el(f'M 0.5,0 L 0.5,{ch}')}{left_bar}</g>
  <g id="{prefix}-right" transform="translate({x + r + cw},{y + r})"><rect width="{r}" height="{ch}" fill="{fill}" fill-opacity="{fill_op}"/>{stroke_el(f'M {r - 0.5},0 L {r - 0.5},{ch}')}{right_bar}</g>
  <g id="{prefix}-topleft" transform="translate({x},{y})"><path d="M 0,{r} A {r},{r} 0 0 1 {r},0 L {r},{r} Z" fill="{fill}" fill-opacity="{fill_op}"/>{stroke_el(f'M 0.5,{r} A {r - 0.5},{r - 0.5} 0 0 1 {r},0.5')}</g>
  <g id="{prefix}-topright" transform="translate({x + r + cw},{y})"><path d="M 0,0 A {r},{r} 0 0 1 {r},{r} L 0,{r} Z" fill="{fill}" fill-opacity="{fill_op}"/>{stroke_el(f'M 0,0.5 A {r - 0.5},{r - 0.5} 0 0 1 {r - 0.5},{r}')}</g>
  <g id="{prefix}-bottomright" transform="translate({x + r + cw},{y + r + ch})"><path d="M {r},0 A {r},{r} 0 0 1 0,{r} L 0,0 Z" fill="{fill}" fill-opacity="{fill_op}"/>{stroke_el(f'M {r - 0.5},0 A {r - 0.5},{r - 0.5} 0 0 1 0,{r - 0.5}')}</g>
  <g id="{prefix}-bottomleft" transform="translate({x},{y + r + ch})"><path d="M {r},{r} A {r},{r} 0 0 1 0,0 L {r},0 Z" fill="{fill}" fill-opacity="{fill_op}"/>{stroke_el(f'M {r},{r - 0.5} A {r - 0.5},{r - 0.5} 0 0 1 0.5,0')}</g>"""


def make_tasks_svg(t: dict) -> str:
    ac = t["colors"]["accent"]
    sm = t["colors"]["semantic"]
    fg = t["colors"]["fg"]
    bd = t["colors"]["border"]
    r, cw, ch = 6, 28, 20
    stride_x = r + cw + r + 8
    stride_y = r + ch + r + 10
    states = [
        ("normal", "#EFE8DC", 0.0, "none", 0.0, fg["inactive"], 2),
        ("hover", "#EFE8DC", 0.08, bd["glassOuterHex"], 0.10, fg["secondary"], 2),
        ("focus", ac["brass"], 0.14, ac["brass"], 0.28, ac["brass"], 2),
        ("minimized", "#EFE8DC", 0.0, "none", 0.0, fg["muted"], 1),
        ("attention", sm["ochre"], 0.18, sm["ochre"], 0.40, sm["ochre"], 3),
        ("progress", sm["sage"], 0.18, sm["sage"], 0.32, sm["sage"], 2),
    ]
    dirs = [("", "bottom"), ("north-", "top"), ("west-", "left"), ("east-", "right")]
    groups = []
    for yi, (dp, edge) in enumerate(dirs):
        for xi, (st, fill, op, strk, sop, bar_col, bar_h) in enumerate(states):
            bar = (edge, bar_col, bar_h) if st in ("focus", "attention", "progress", "normal") else None
            if st == "normal":
                bar = (edge, fg["muted"], 2)
            groups.append(_rounded_9slice_group(f"{dp}{st}", 4 + xi * stride_x, 4 + yi * stride_y, cw, ch, r, fill, op, strk, sop, bar))
    # Add hint margins for normal
    groups.append(f"""  <rect id="normal-hint-top-margin" x="20" y="4" width="2" height="4" fill="#0f0" opacity="0"/>
  <rect id="normal-hint-bottom-margin" x="20" y="{4 + r + ch + r - 4}" width="2" height="4" fill="#0f0" opacity="0"/>
  <rect id="normal-hint-left-margin" x="4" y="18" width="6" height="2" fill="#0f0" opacity="0"/>
  <rect id="normal-hint-right-margin" x="{4 + r + cw + r - 6}" y="18" width="6" height="2" fill="#0f0" opacity="0"/>""")
    tw = 8 + len(states) * stride_x
    th = 8 + len(dirs) * stride_y
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{tw}" height="{th}" viewBox="0 0 {tw} {th}">
  <defs>{_color_scheme_style(t)}</defs>
{chr(10).join(groups)}
</svg>
"""


def make_viewitem_svg(t: dict) -> str:
    ac = t["colors"]["accent"]
    bd = t["colors"]["border"]
    r, cw, ch = 8, 28, 18
    stride = r + cw + r + 8
    items = [
        ("normal", "#191613", 0.0, "none", 0.0),
        ("hover", "#EFE8DC", 0.07, bd["glassOuterHex"], 0.09),
        ("selected", ac["brass"], 0.16, ac["brass"], 0.34),
        ("selected+hover", ac["brass"], 0.22, ac["brassHover"], 0.48),
    ]
    groups = [
        _rounded_9slice_group(name, 4 + i * stride, 4, cw, ch, r, f, op, s, sop)
        for i, (name, f, op, s, sop) in enumerate(items)
    ]
    tw = 8 + len(items) * stride
    th = 8 + r + ch + r
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{tw}" height="{th}" viewBox="0 0 {tw} {th}">
  <defs>{_color_scheme_style(t)}</defs>
  <rect id="hint-tile-center" x="0" y="0" width="2" height="2" fill="#800080" opacity="0"/>
{chr(10).join(groups)}
</svg>
"""


def make_button_svg(t: dict) -> str:
    bg = t["colors"]["bg"]
    ac = t["colors"]["accent"]
    bd = t["colors"]["border"]
    r, cw, ch = 8, 28, 16
    stride_x = r + cw + r + 8
    stride_y = r + ch + r + 10
    rows = [
        ("", [
            ("normal", bg["surface"], 1.0, bd["glassOuterHex"], 0.12),
            ("hover", bg["surfaceHover"], 1.0, ac["brass"], 0.38),
            ("pressed", bg["surfaceActive"], 1.0, ac["brass"], 0.55),
            ("focus", bg["surface"], 1.0, ac["brass"], 0.72),
        ]),
        ("toolbutton-", [
            ("hover", "#EFE8DC", 0.08, bd["glassOuterHex"], 0.12),
            ("pressed", "#EFE8DC", 0.13, ac["brass"], 0.35),
            ("focus", ac["brass"], 0.12, ac["brass"], 0.50),
        ]),
    ]
    groups = []
    for yi, (prefix, states) in enumerate(rows):
        for xi, (st, f, op, s, sop) in enumerate(states):
            x = 4 + xi * stride_x
            y = 4 + yi * stride_y
            groups.append(_rounded_9slice_group(f"{prefix}{st}", x, y, cw, ch, r, f, op, s, sop))
            groups.append(
                f'  <rect id="{prefix}{st}-hint-top-margin" x="{x + r + cw // 2}" y="{y}" width="2" height="4" fill="#0f0" opacity="0"/>\n'
                f'  <rect id="{prefix}{st}-hint-bottom-margin" x="{x + r + cw // 2}" y="{y + r + ch + r - 4}" width="2" height="4" fill="#0f0" opacity="0"/>\n'
                f'  <rect id="{prefix}{st}-hint-left-margin" x="{x}" y="{y + r + ch // 2}" width="8" height="2" fill="#0f0" opacity="0"/>\n'
                f'  <rect id="{prefix}{st}-hint-right-margin" x="{x + r + cw + r - 8}" y="{y + r + ch // 2}" width="8" height="2" fill="#0f0" opacity="0"/>'
            )
    tw = 8 + 4 * stride_x
    th = 8 + 2 * stride_y
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{tw}" height="{th}" viewBox="0 0 {tw} {th}">
  <defs>{_color_scheme_style(t)}</defs>
{chr(10).join(groups)}
</svg>
"""


def make_plasmoidheading_svg(t: dict) -> str:
    bd = t["colors"]["border"]
    bg = t["colors"]["bg"]
    hdr = _rounded_9slice_group("header", 4, 4, 24, 16, 4, bg["void"], 0.25, bd["glassOuterHex"], 0.08)
    # Add crisp bottom divider inside header-bottom
    hdr += f'\n  <rect x="4" y="27" width="32" height="1" fill="{bd["glassOuterHex"]}" fill-opacity="0.09"/>'
    ftr = _rounded_9slice_group("footer", 44, 4, 24, 16, 4, bg["void"], 0.25, bd["glassOuterHex"], 0.08)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="84" height="36" viewBox="0 0 84 36">
  <defs>{_color_scheme_style(t)}</defs>
  <rect id="hint-stretch-borders" x="0" y="0" width="2" height="2" fill="#800080" opacity="0"/>
  <rect id="hint-top-margin" x="18" y="4" width="2" height="4" fill="#0f0" opacity="0"/>
  <rect id="hint-bottom-margin" x="18" y="24" width="2" height="4" fill="#0f0" opacity="0"/>
  <rect id="hint-left-margin" x="4" y="15" width="4" height="2" fill="#0f0" opacity="0"/>
  <rect id="hint-right-margin" x="32" y="15" width="4" height="2" fill="#0f0" opacity="0"/>
{hdr}
{ftr}
</svg>
"""


# ---------------------------------------------------------------------------
# 3. Kvantum Qt6 Theme (kvconfig + deterministic KvGnomeDark SVG re-skin)
# ---------------------------------------------------------------------------

def make_kvantum_config(t: dict) -> str:
    src = (KV_SOURCE_DIR / "KvGnomeDark.kvconfig").read_text(encoding="utf-8")
    c = t["colors"]
    bg, fg, ac, sm, bd = c["bg"], c["fg"], c["accent"], c["semantic"], c["border"]

    general_overrides = {
        "author": t["meta"]["author"],
        "comment": t["meta"]["description"],
        "scroll_width": "8",
        "scroll_arrows": "false",
        "scroll_min_extent": "48",
        "transient_scrollbar": "true",
        "transient_groove": "false",
        "slider_width": "3",
        "slider_handle_width": "18",
        "slider_handle_length": "18",
        "tickless_slider_handle_size": "18",
        "progressbar_thickness": "3",
        "translucent_windows": "false",
        "reduce_window_opacity": "0",
        "blurring": "true",
        "popup_blurring": "true",
        "reduce_menu_opacity": "10",
        "menu_shadow_depth": "8",
        "tooltip_shadow_depth": "6",
        "layout_spacing": "6",
        "layout_margin": "10",
        "combo_focus_rect": "false",
        "animate_states": "true",
        "respect_DE": "true",
        "dark_titlebar": "true",
        "opaque": "kaffeine,kmplayer,subtitlecomposer,kdenlive,vlc,smplayer,kamoso,QtCreator,VirtualBox,dragon,digikam",
    }
    color_overrides = {
        "window.color": bg["canvas"],
        "inactive.window.color": bg["inactive"],
        "base.color": bg["canvas"],
        "inactive.base.color": bg["inactive"],
        "alt.base.color": bg["canvasAlt"],
        "inactive.alt.base.color": bg["canvas"],
        "button.color": bg["surface"],
        "light.color": bd["outerStrong"],
        "mid.light.color": bd["outer"],
        "dark.color": bg["void"],
        "mid.color": bd["subtle"],
        "highlight.color": ac["brass"],
        "inactive.highlight.color": ac["brassSoft"],
        "text.color": fg["primary"],
        "inactive.text.color": fg["inactive"],
        "window.text.color": fg["primary"],
        "inactive.window.text.color": fg["inactive"],
        "button.text.color": fg["primary"],
        "disabled.text.color": fg["muted"],
        "tooltip.text.color": fg["primary"],
        "highlight.text.color": fg["onAccent"],
        "link.color": sm["link"],
        "link.visited.color": sm["visited"],
        "progress.indicator.text.color": fg["onAccent"],
    }

    out_lines: list[str] = []
    section = ""
    seen_gen: set[str] = set()
    seen_col: set[str] = set()

    for line in src.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if section == "%General":
                for k, v in general_overrides.items():
                    if k not in seen_gen:
                        out_lines.append(f"{k}={v}")
            elif section == "GeneralColors":
                for k, v in color_overrides.items():
                    if k not in seen_col:
                        out_lines.append(f"{k}={v}")
            section = stripped[1:-1]
            out_lines.append(line)
            continue

        if "=" in line and section in ("%General", "GeneralColors"):
            k = line.split("=", 1)[0].strip()
            if section == "%General" and k in general_overrides:
                out_lines.append(f"{k}={general_overrides[k]}")
                seen_gen.add(k)
                continue
            if section == "GeneralColors" and k in color_overrides:
                out_lines.append(f"{k}={color_overrides[k]}")
                seen_col.add(k)
                continue
        # Ensure menu/tooltip/button text colors use warm espresso/ivory
        if "=" in line and section not in ("%General", "GeneralColors"):
            k, v = line.split("=", 1)
            v_low = v.strip().lower()
            if k.strip() == "text.focus.color":
                out_lines.append(f"{k}={ac['brass']}")
                continue
            if k.strip() == "text.press.color":
                out_lines.append(f"{k}={fg['onAccent'] if section in ('MenuItem', 'ItemView') else fg['primary']}")
                continue
            if k.strip() == "text.normal.color" and v_low in ("white", "#ffffff", "#eeeeec"):
                out_lines.append(f"{k}={fg['primary']}")
                continue
            if k.strip() == "text.toggle.color" and v_low in ("white", "#ffffff"):
                out_lines.append(f"{k}={fg['primary']}")
                continue
        out_lines.append(line)

    # Set tooltip interior & frame polish nicely by appending no duplicate sections; check existing keys
    return "\n".join(out_lines) + "\n"


def make_kvantum_svg(t: dict) -> str:
    """Deterministically re-skin KvGnomeDark.svg onto Atelier Espresso tokens, preserving 100% of IDs."""
    src = (KV_SOURCE_DIR / "KvGnomeDark.svg").read_text(encoding="utf-8")
    c = t["colors"]
    bg, bd, fg, ac, sm = c["bg"], c["border"], c["fg"], c["accent"], c["semantic"]

    # Map every single hex color found in KvGnomeDark.svg (49 unique colors)
    color_map = {
        # Accents (GNOME blue / purple -> Antique Brass & Muted Sage/Ochre)
        "#15539e": ac["brass"],
        "#1b6acb": ac["brassHover"],
        "#3584e4": ac["brassHover"],
        "#3daee9": ac["brass"],
        "#b74aff": sm["ochre"],
        # Deep shadows / outlines -> Void espresso
        "#050505": "#070605",
        "#070707": "#090807",
        "#080808": "#0a0807",
        "#090909": "#0b0908",
        "#0a0a0a": "#0c0a08",
        "#0d0d0d": bg["void"],
        "#0f0f0f": "#0e0c0a",
        "#141414": bg["canvas"],
        "#171717": "#110f0d",
        "#191919": bg["canvas"],
        "#1b1b1b": bg["canvas"],
        "#1e1e1e": bg["canvasAlt"],
        "#202020": bg["canvasAlt"],
        "#232323": "#171411",
        "#252525": bg["surface"],
        "#262626": bg["surface"],
        "#282828": bg["surface"],
        "#2a2a2a": "#1c1815",
        "#2d2d2d": bg["surfaceElevated"],
        "#2e2e2e": "#1f1b17",
        "#2e2f30": "#201c18",
        "#2f2f2f": bg["surfaceHover"],
        "#2f2f31": bg["surfaceHover"],
        "#303030": bg["surfaceHover"],
        "#313133": "#24201c",
        "#323232": bd["subtle"],
        "#353535": bg["surfaceActive"],
        "#373737": bd["outer"],
        "#383839": bd["outer"],
        "#393939": "#312c26",
        "#3b3b3d": "#342e28",
        "#423b36": "#3d352e",
        "#454547": bd["outerStrong"],
        "#464646": "#3c352f",
        "#5a5a5a": "#514840",
        "#646464": "#5e554b",
        "#7b7b7b": fg["muted"],
        "#969696": fg["inactive"],
        "#a4a4a3": "#aba193",
        "#a5a5a5": fg["secondary"],
        "#c8c8c8": "#cec5b7",
        "#c9c9c7": "#d4cbc0",
        "#d2d2d2": "#ded6ca",
        "#eeeeec": fg["primary"],
    }

    def repl(match: re.Match[str]) -> str:
        col = match.group(0).lower()
        return color_map.get(col, match.group(0))

    return re.sub(r"#[0-9a-fA-F]{6}", repl, src)


# ---------------------------------------------------------------------------
# 4. Aurorae v2 Window Decoration & Sculpted Editorial Dots
# ---------------------------------------------------------------------------

def make_aurorae_rc(t: dict) -> str:
    fg = t["colors"]["fg"]
    return f"""[General]
ActiveFocusedTabColor=200,164,107
ActiveTextColor={rgb_str(fg['primary'])}
ActiveUnfocusedTabColor=148,139,128
InactiveFocusedTabColor=110,102,92
InactiveTextColor={rgb_str(fg['titleInactive'])}
InactiveUnfocusedTabColor=92,85,77
TitleAlignment=Center
TitleVerticalAlignment=Center
UseTextShadow=false
LeftButtons=XAI
RightButtons=SMH
Shadow=true
Animation=1

[Layout]
BorderLeft=2
BorderRight=2
BorderBottom=2
TitleEdgeTop=6
TitleEdgeBottom=6
TitleEdgeLeft=14
TitleEdgeRight=14
TitleBorderLeft=12
TitleBorderRight=12
TitleHeight=24
ButtonWidth=20
ButtonHeight=20
ButtonSpacing=10
ButtonMarginTop=4
ButtonMarginLeft=0
ButtonMarginRight=0
ExplicitButtonSpacer=0
PaddingTop=16
PaddingBottom=24
PaddingLeft=20
PaddingRight=20
TitleEdgeTopMaximized=4
TitleEdgeBottomMaximized=4
TitleEdgeLeftMaximized=12
TitleEdgeRightMaximized=12
"""


def make_aurorae_decoration_svg(t: dict) -> str:
    """Exact 1:1 Aurorae v2 9-slice decoration with full-tile bounding rects, smooth shadows,
    tonal titlebar split, and continuous 1.5px Antique Brass active window border."""
    bg = t["colors"]["bg"]
    bd = t["colors"]["border"]
    ac = t["colors"]["accent"]

    # Must match AtelierEspressorc [Layout]
    pl, pr, pt, pb = 20, 20, 16, 24
    title_h = 36  # TitleEdgeTop(6) + TitleHeight(24) + TitleEdgeBottom(6)
    inner_l, inner_r, inner_b = 16, 16, 10
    r_top, r_bot = 10, 8
    cw, ch = 80, 40

    LW = pl + inner_l
    RW = inner_r + pr
    TH = pt + title_h
    BH = inner_b + pb

    def frame_block(
        prefix: str,
        oy: int,
        title_fill: str,
        body_fill: str,
        border_col: str,
        border_w: float,
        border_op: float,
        hl_op: float,
        sep_op: float,
        sh_top: float,
        sh_side: float,
        sh_bot: float,
    ) -> str:
        # Smooth uniform drop shadow across top, sides, and bottom (zero seam steps)
        b_ins = border_w / 2.0
        sh_w_top = pt
        sh_w_side = pl
        sh_w_bot = pb
        rt_sh = max(pt, pl) + r_top
        rb_sh = max(pb, pl) + r_bot

        # Use clean per-prefix gradient IDs
        g = f"{prefix}"
        defs = f"""
    <linearGradient id="{g}-st" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stop-color="#040302" stop-opacity="{sh_top:.3f}"/>
      <stop offset="35%" stop-color="#040302" stop-opacity="{sh_top * 0.46:.3f}"/>
      <stop offset="72%" stop-color="#040302" stop-opacity="{sh_top * 0.13:.3f}"/>
      <stop offset="100%" stop-color="#040302" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="{g}-sl" x1="1" y1="0" x2="0" y2="0">
      <stop offset="0%" stop-color="#040302" stop-opacity="{sh_side:.3f}"/>
      <stop offset="35%" stop-color="#040302" stop-opacity="{sh_side * 0.46:.3f}"/>
      <stop offset="72%" stop-color="#040302" stop-opacity="{sh_side * 0.13:.3f}"/>
      <stop offset="100%" stop-color="#040302" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="{g}-sr" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#040302" stop-opacity="{sh_side:.3f}"/>
      <stop offset="35%" stop-color="#040302" stop-opacity="{sh_side * 0.46:.3f}"/>
      <stop offset="72%" stop-color="#040302" stop-opacity="{sh_side * 0.13:.3f}"/>
      <stop offset="100%" stop-color="#040302" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="{g}-sb" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#040302" stop-opacity="{sh_bot:.3f}"/>
      <stop offset="35%" stop-color="#040302" stop-opacity="{sh_bot * 0.46:.3f}"/>
      <stop offset="72%" stop-color="#040302" stop-opacity="{sh_bot * 0.13:.3f}"/>
      <stop offset="100%" stop-color="#040302" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="{g}-ctl" cx="{pl + r_top}" cy="{pt + r_top}" r="{rt_sh}" gradientUnits="userSpaceOnUse">
      <stop offset="{r_top / rt_sh:.3f}" stop-color="#040302" stop-opacity="{sh_side:.3f}"/>
      <stop offset="{(r_top + sh_w_side * 0.35) / rt_sh:.3f}" stop-color="#040302" stop-opacity="{sh_side * 0.46:.3f}"/>
      <stop offset="{(r_top + sh_w_side * 0.72) / rt_sh:.3f}" stop-color="#040302" stop-opacity="{sh_side * 0.13:.3f}"/>
      <stop offset="100%" stop-color="#040302" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="{g}-ctr" cx="{inner_r - r_top}" cy="{pt + r_top}" r="{rt_sh}" gradientUnits="userSpaceOnUse">
      <stop offset="{r_top / rt_sh:.3f}" stop-color="#040302" stop-opacity="{sh_side:.3f}"/>
      <stop offset="{(r_top + sh_w_side * 0.35) / rt_sh:.3f}" stop-color="#040302" stop-opacity="{sh_side * 0.46:.3f}"/>
      <stop offset="{(r_top + sh_w_side * 0.72) / rt_sh:.3f}" stop-color="#040302" stop-opacity="{sh_side * 0.13:.3f}"/>
      <stop offset="100%" stop-color="#040302" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="{g}-cbl" cx="{pl + r_bot}" cy="{inner_b - r_bot}" r="{rb_sh}" gradientUnits="userSpaceOnUse">
      <stop offset="{r_bot / rb_sh:.3f}" stop-color="#040302" stop-opacity="{sh_bot:.3f}"/>
      <stop offset="{(r_bot + sh_w_bot * 0.35) / rb_sh:.3f}" stop-color="#040302" stop-opacity="{sh_bot * 0.46:.3f}"/>
      <stop offset="{(r_bot + sh_w_bot * 0.72) / rb_sh:.3f}" stop-color="#040302" stop-opacity="{sh_bot * 0.13:.3f}"/>
      <stop offset="100%" stop-color="#040302" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="{g}-cbr" cx="{inner_r - r_bot}" cy="{inner_b - r_bot}" r="{rb_sh}" gradientUnits="userSpaceOnUse">
      <stop offset="{r_bot / rb_sh:.3f}" stop-color="#040302" stop-opacity="{sh_bot:.3f}"/>
      <stop offset="{(r_bot + sh_w_bot * 0.35) / rb_sh:.3f}" stop-color="#040302" stop-opacity="{sh_bot * 0.46:.3f}"/>
      <stop offset="{(r_bot + sh_w_bot * 0.72) / rb_sh:.3f}" stop-color="#040302" stop-opacity="{sh_bot * 0.13:.3f}"/>
      <stop offset="100%" stop-color="#040302" stop-opacity="0"/>
    </radialGradient>"""

        # Note: every single tile starts with an explicit full-tile spacer rect (opacity 0.001)
        # so QSvgRenderer::boundsOnElement returns EXACT tile geometry with zero corner notch shifts!
        # Subtle brass outer rim on top-left corner matches left (x=pl+b_ins) and top (y=pt+b_ins)
        tl_border_r = r_top - b_ins
        bl_border_r = r_bot - b_ins
        hl_el_top = f'<rect x="0" y="{pt + border_w:.2f}" width="{cw}" height="1" fill="{bd["innerHighlightHex"]}" fill-opacity="{hl_op:.3f}"/>' if hl_op > 0 else ""
        # Tapered inner sheen along the top corner curve only (no abrupt vertical stop)
        hl_el_tl = f'<rect x="{pl + r_top}" y="{pt + border_w:.2f}" width="{LW - pl - r_top}" height="1" fill="{bd["innerHighlightHex"]}" fill-opacity="{hl_op:.3f}"/>' if hl_op > 0 else ""
        hl_el_tr = f'<rect x="0" y="{pt + border_w:.2f}" width="{inner_r - r_top}" height="1" fill="{bd["innerHighlightHex"]}" fill-opacity="{hl_op:.3f}"/>' if hl_op > 0 else ""

        groups = f"""
  <g id="{prefix}-topleft" transform="translate(0,{oy})">
    <rect x="0" y="0" width="{LW}" height="{TH}" fill="none" stroke="none"/>
    <path d="M 0,0 L {LW},0 L {LW},{pt} L {pl + r_top},{pt} A {r_top},{r_top} 0 0 0 {pl},{pt + r_top} L {pl},{TH} L 0,{TH} Z" fill="url(#{g}-ctl)"/>
    <path d="M {pl},{TH} L {pl},{pt + r_top} A {r_top},{r_top} 0 0 1 {pl + r_top},{pt} L {LW},{pt} L {LW},{TH} Z" fill="{title_fill}"/>
    <rect x="{pl}" y="{TH - 1}" width="{LW - pl}" height="1" fill="{bd['glassOuterHex']}" fill-opacity="{sep_op:.3f}"/>
    <path d="M {pl + b_ins:.2f},{TH} L {pl + b_ins:.2f},{pt + r_top} A {tl_border_r:.2f},{tl_border_r:.2f} 0 0 1 {pl + r_top},{pt + b_ins:.2f} L {LW},{pt + b_ins:.2f}" fill="none" stroke="{border_col}" stroke-opacity="{border_op:.3f}" stroke-width="{border_w:.2f}"/>
    {hl_el_tl}
  </g>
  <g id="{prefix}-top" transform="translate({LW},{oy})">
    <rect x="0" y="0" width="{cw}" height="{TH}" fill="none" stroke="none"/>
    <rect x="0" y="0" width="{cw}" height="{pt}" fill="url(#{g}-st)"/>
    <rect x="0" y="{pt}" width="{cw}" height="{title_h}" fill="{title_fill}"/>
    <rect x="0" y="{TH - 1}" width="{cw}" height="1" fill="{bd['glassOuterHex']}" fill-opacity="{sep_op:.3f}"/>
    <rect x="0" y="{pt}" width="{cw}" height="{border_w:.2f}" fill="{border_col}" fill-opacity="{border_op:.3f}"/>
    {hl_el_top}
  </g>
  <g id="{prefix}-topright" transform="translate({LW + cw},{oy})">
    <rect x="0" y="0" width="{RW}" height="{TH}" fill="none" stroke="none"/>
    <path d="M 0,0 L {RW},0 L {RW},{TH} L {inner_r},{TH} L {inner_r},{pt + r_top} A {r_top},{r_top} 0 0 0 {inner_r - r_top},{pt} L 0,{pt} Z" fill="url(#{g}-ctr)"/>
    <path d="M 0,{pt} L {inner_r - r_top},{pt} A {r_top},{r_top} 0 0 1 {inner_r},{pt + r_top} L {inner_r},{TH} L 0,{TH} Z" fill="{title_fill}"/>
    <rect x="0" y="{TH - 1}" width="{inner_r}" height="1" fill="{bd['glassOuterHex']}" fill-opacity="{sep_op:.3f}"/>
    <path d="M 0,{pt + b_ins:.2f} L {inner_r - r_top},{pt + b_ins:.2f} A {tl_border_r:.2f},{tl_border_r:.2f} 0 0 1 {inner_r - b_ins:.2f},{pt + r_top} L {inner_r - b_ins:.2f},{TH}" fill="none" stroke="{border_col}" stroke-opacity="{border_op:.3f}" stroke-width="{border_w:.2f}"/>
    {hl_el_tr}
  </g>
  <g id="{prefix}-left" transform="translate(0,{oy + TH})">
    <rect x="0" y="0" width="{LW}" height="{ch}" fill="none" stroke="none"/>
    <rect x="0" y="0" width="{pl}" height="{ch}" fill="url(#{g}-sl)"/>
    <rect x="{pl}" y="0" width="{inner_l}" height="{ch}" fill="{body_fill}"/>
    <rect x="{pl}" y="0" width="{border_w:.2f}" height="{ch}" fill="{border_col}" fill-opacity="{border_op:.3f}"/>
  </g>
  <g id="{prefix}-center" transform="translate({LW},{oy + TH})">
    <rect x="0" y="0" width="{cw}" height="{ch}" fill="{body_fill}"/>
  </g>
  <g id="{prefix}-right" transform="translate({LW + cw},{oy + TH})">
    <rect x="0" y="0" width="{RW}" height="{ch}" fill="none" stroke="none"/>
    <rect x="{inner_r}" y="0" width="{pr}" height="{ch}" fill="url(#{g}-sr)"/>
    <rect x="0" y="0" width="{inner_r}" height="{ch}" fill="{body_fill}"/>
    <rect x="{inner_r - border_w:.2f}" y="0" width="{border_w:.2f}" height="{ch}" fill="{border_col}" fill-opacity="{border_op:.3f}"/>
  </g>
  <g id="{prefix}-bottomleft" transform="translate(0,{oy + TH + ch})">
    <rect x="0" y="0" width="{LW}" height="{BH}" fill="none" stroke="none"/>
    <path d="M 0,0 L {pl},0 L {pl},{inner_b - r_bot} A {r_bot},{r_bot} 0 0 0 {pl + r_bot},{inner_b} L {LW},{inner_b} L {LW},{BH} L 0,{BH} Z" fill="url(#{g}-cbl)"/>
    <path d="M {pl},0 L {LW},0 L {LW},{inner_b} L {pl + r_bot},{inner_b} A {r_bot},{r_bot} 0 0 1 {pl},{inner_b - r_bot} Z" fill="{body_fill}"/>
    <path d="M {pl + b_ins:.2f},0 L {pl + b_ins:.2f},{inner_b - r_bot} A {bl_border_r:.2f},{bl_border_r:.2f} 0 0 0 {pl + r_bot},{inner_b - b_ins:.2f} L {LW},{inner_b - b_ins:.2f}" fill="none" stroke="{border_col}" stroke-opacity="{border_op:.3f}" stroke-width="{border_w:.2f}"/>
  </g>
  <g id="{prefix}-bottom" transform="translate({LW},{oy + TH + ch})">
    <rect x="0" y="0" width="{cw}" height="{BH}" fill="none" stroke="none"/>
    <rect x="0" y="{inner_b}" width="{cw}" height="{pb}" fill="url(#{g}-sb)"/>
    <rect x="0" y="0" width="{cw}" height="{inner_b}" fill="{body_fill}"/>
    <rect x="0" y="{inner_b - border_w:.2f}" width="{cw}" height="{border_w:.2f}" fill="{border_col}" fill-opacity="{border_op:.3f}"/>
  </g>
  <g id="{prefix}-bottomright" transform="translate({LW + cw},{oy + TH + ch})">
    <rect x="0" y="0" width="{RW}" height="{BH}" fill="none" stroke="none"/>
    <path d="M 0,{inner_b} L {inner_r - r_bot},{inner_b} A {r_bot},{r_bot} 0 0 0 {inner_r},{inner_b - r_bot} L {inner_r},0 L {RW},0 L {RW},{BH} L 0,{BH} Z" fill="url(#{g}-cbr)"/>
    <path d="M 0,0 L {inner_r},0 L {inner_r},{inner_b - r_bot} A {r_bot},{r_bot} 0 0 1 {inner_r - r_bot},{inner_b} L 0,{inner_b} Z" fill="{body_fill}"/>
    <path d="M {inner_r - b_ins:.2f},0 L {inner_r - b_ins:.2f},{inner_b - r_bot} A {bl_border_r:.2f},{bl_border_r:.2f} 0 0 1 {inner_r - r_bot},{inner_b - b_ins:.2f} L 0,{inner_b - b_ins:.2f}" fill="none" stroke="{border_col}" stroke-opacity="{border_op:.3f}" stroke-width="{border_w:.2f}"/>
  </g>"""
        return defs, groups

    act_defs, act_g = frame_block(
        "decoration", 0,
        title_fill=bg["titleActive"], body_fill=bg["canvas"],
        border_col=ac["brass"], border_w=1.5, border_op=0.88,
        hl_op=0.14, sep_op=0.07,
        sh_top=0.44, sh_side=0.44, sh_bot=0.48,
    )
    frame_h = TH + ch + BH
    oy_inact = frame_h + 20
    inact_defs, inact_g = frame_block(
        "decoration-inactive", oy_inact,
        title_fill=bg["titleInactive"], body_fill=bg["inactive"],
        border_col=bd["outer"], border_w=1.0, border_op=0.80,
        hl_op=0.0, sep_op=0.04,
        sh_top=0.20, sh_side=0.20, sh_bot=0.24,
    )

    frame_w = LW + cw + RW
    mx = frame_w + 24
    # Each mask-* tile MUST match decoration-* exact tile dimensions (LWxTH, cwxTH, RWxTH, ...)
    # with a full-tile fill="none" spacer rect and the solid #000000 rounded window shape inside at (pl, pt).
    mask_g = f"""
  <g id="mask-topleft" transform="translate({mx},0)">
    <rect x="0" y="0" width="{LW}" height="{TH}" fill="none" stroke="none"/>
    <path d="M {pl},{TH} L {pl},{pt + r_top} A {r_top},{r_top} 0 0 1 {pl + r_top},{pt} L {LW},{pt} L {LW},{TH} Z" fill="#000000"/>
  </g>
  <g id="mask-top" transform="translate({mx + LW},0)">
    <rect x="0" y="0" width="{cw}" height="{TH}" fill="none" stroke="none"/>
    <rect x="0" y="{pt}" width="{cw}" height="{title_h}" fill="#000000"/>
  </g>
  <g id="mask-topright" transform="translate({mx + LW + cw},0)">
    <rect x="0" y="0" width="{RW}" height="{TH}" fill="none" stroke="none"/>
    <path d="M 0,{pt} L {inner_r - r_top},{pt} A {r_top},{r_top} 0 0 1 {inner_r},{pt + r_top} L {inner_r},{TH} L 0,{TH} Z" fill="#000000"/>
  </g>
  <g id="mask-left" transform="translate({mx},{TH})">
    <rect x="0" y="0" width="{LW}" height="{ch}" fill="none" stroke="none"/>
    <rect x="{pl}" y="0" width="{inner_l}" height="{ch}" fill="#000000"/>
  </g>
  <g id="mask-center" transform="translate({mx + LW},{TH})">
    <rect x="0" y="0" width="{cw}" height="{ch}" fill="#000000"/>
  </g>
  <g id="mask-right" transform="translate({mx + LW + cw},{TH})">
    <rect x="0" y="0" width="{RW}" height="{ch}" fill="none" stroke="none"/>
    <rect x="0" y="0" width="{inner_r}" height="{ch}" fill="#000000"/>
  </g>
  <g id="mask-bottomleft" transform="translate({mx},{TH + ch})">
    <rect x="0" y="0" width="{LW}" height="{BH}" fill="none" stroke="none"/>
    <path d="M {pl},0 L {LW},0 L {LW},{inner_b} L {pl + r_bot},{inner_b} A {r_bot},{r_bot} 0 0 1 {pl},{inner_b - r_bot} Z" fill="#000000"/>
  </g>
  <g id="mask-bottom" transform="translate({mx + LW},{TH + ch})">
    <rect x="0" y="0" width="{cw}" height="{BH}" fill="none" stroke="none"/>
    <rect x="0" y="0" width="{cw}" height="{inner_b}" fill="#000000"/>
  </g>
  <g id="mask-bottomright" transform="translate({mx + LW + cw},{TH + ch})">
    <rect x="0" y="0" width="{RW}" height="{BH}" fill="none" stroke="none"/>
    <path d="M 0,0 L {inner_r},0 L {inner_r},{inner_b - r_bot} A {r_bot},{r_bot} 0 0 1 {inner_r - r_bot},{inner_b} L 0,{inner_b} Z" fill="#000000"/>
  </g>"""

    total_w = mx + frame_w + 12
    total_h = oy_inact + frame_h + 12

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}">
  <defs>
    {_color_scheme_style(t)}
    {act_defs}
    {inact_defs}
  </defs>
{act_g}
{inact_g}
{mask_g}
</svg>
"""


def make_aurorae_button_svg(t: dict, kind: str) -> str:
    """Sculpted Editorial Dot button SVG with exact Aurorae 5-state IDs."""
    c = t["colors"]
    dots, ac, sm, bd = c["dots"], c["accent"], c["semantic"], c["border"]
    glyph_color = dots["glyph"]

    palette = {
        "close": (sm["terracotta"], sm["terracottaPressed"]),
        "maximize": (ac["brass"], ac["brassPressed"]),
        "restore": (ac["brass"], ac["brassPressed"]),
        "minimize": (sm["sage"], sm["sagePressed"]),
        "alldesktops": (dots["utilityHover"], dots["utilityPressed"]),
        "keepabove": (dots["utilityHover"], dots["utilityPressed"]),
        "keepbelow": (dots["utilityHover"], dots["utilityPressed"]),
        "help": (dots["utilityHover"], dots["utilityPressed"]),
        "shade": (dots["utilityHover"], dots["utilityPressed"]),
    }
    hover_col, press_col = palette[kind]

    # Crisp 10x10-bounded glyphs centered at (10, 10)
    glyphs = {
        "close": f'<path d="M 7.2,7.2 L 12.8,12.8 M 12.8,7.2 L 7.2,12.8" stroke="{glyph_color}" stroke-width="1.45" stroke-linecap="round"/>',
        "maximize": f'<path d="M 7.6,10 L 12.4,10 M 10,7.6 L 10,12.4" stroke="{glyph_color}" stroke-width="1.45" stroke-linecap="round"/>',
        "restore": f'<rect x="7.4" y="8.6" width="4.2" height="4.2" rx="0.8" fill="none" stroke="{glyph_color}" stroke-width="1.2"/><path d="M 9,8.6 L 9,7.4 L 12.8,7.4 L 12.8,11.2 L 11.6,11.2" fill="none" stroke="{glyph_color}" stroke-width="1.1" stroke-linecap="round"/>',
        "minimize": f'<path d="M 7.2,10 L 12.8,10" stroke="{glyph_color}" stroke-width="1.5" stroke-linecap="round"/>',
        "alldesktops": f'<circle cx="10" cy="10" r="2.2" fill="{glyph_color}"/>',
        "keepabove": f'<path d="M 7.2,11.2 L 10,8.2 L 12.8,11.2" fill="none" stroke="{glyph_color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
        "keepbelow": f'<path d="M 7.2,8.8 L 10,11.8 L 12.8,8.8" fill="none" stroke="{glyph_color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
        "help": f'<path d="M 8.5,8.3 A 1.7,1.5 0 1 1 10.6,9.8 C 10.1,10.1 10,10.4 10,10.9" fill="none" stroke="{glyph_color}" stroke-width="1.35" stroke-linecap="round"/><circle cx="10" cy="12.6" r="0.85" fill="{glyph_color}"/>',
        "shade": f'<path d="M 7.2,7.8 L 12.8,7.8 M 7.2,11.8 L 10,9.5 L 12.8,11.8" fill="none" stroke="{glyph_color}" stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round"/>',
    }
    glyph = glyphs[kind]
    ring = bd["dotRingHex"]
    ring_op = bd["dotRingOpacity"]

    def state_g(sid: str, ox: int, dot_fill: str, stroke: str, stroke_op: float, show_glyph: bool, pressed: bool = False) -> str:
        g_el = glyph if show_glyph else ""
        inner = f'<circle cx="10" cy="10" r="5.5" fill="none" stroke="#000000" stroke-opacity="0.22" stroke-width="0.9"/>' if pressed else ""
        return f"""  <g id="{sid}" transform="translate({ox},0)">
    <rect x="0" y="0" width="20" height="20" fill="#000000" fill-opacity="0.001"/>
    <circle cx="10" cy="10" r="6" fill="{dot_fill}" stroke="{stroke}" stroke-opacity="{stroke_op}" stroke-width="0.8"/>
    {inner}
    {g_el}
  </g>"""

    parts = [
        state_g("active-center", 0, dots["rest"], ac["brass"], 0.34, False),
        state_g("hover-center", 24, hover_col, "#FFF4E2", 0.22, True),
        state_g("pressed-center", 48, press_col, "#000000", 0.25, True, pressed=True),
        state_g("inactive-center", 72, dots["inactive"], ring, 0.05, False),
        state_g("deactivated-center", 96, dots["inactive"], ring, 0.04, False),
    ]
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="116" height="20" viewBox="0 0 116 20">
{chr(10).join(parts)}
</svg>
"""


# ---------------------------------------------------------------------------
# 5. Custom Brass-Tinted Icon Overlay (22 scalable places SVGs)
# ---------------------------------------------------------------------------

def make_folder_svg(t: dict, glyph: str = "", open_style: bool = False, variant: str = "folder") -> str:
    ac = t["colors"]["accent"]
    bg = t["colors"]["bg"]
    brass = ac["brass"]
    brass_light = ac["brassHover"]
    brass_dark = ac["brassMuted"]

    if variant == "trash" or variant == "trash-full":
        items = ""
        if variant == "trash-full":
            items = f"""
  <path d="M 21,17 L 26,11 L 34,15 L 30,21 Z" fill="{brass}" fill-opacity="0.82"/>
  <path d="M 33,18 L 41,12 L 45,19 L 37,22 Z" fill="{brass_light}" fill-opacity="0.72"/>"""
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="tb" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#28231E"/>
      <stop offset="1" stop-color="#191613"/>
    </linearGradient>
    <linearGradient id="tl" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{brass_dark}"/>
      <stop offset="0.5" stop-color="{brass_light}"/>
      <stop offset="1" stop-color="{brass_dark}"/>
    </linearGradient>
  </defs>{items}
  <path d="M 16,20 L 48,20 L 45,53 A 3,3 0 0 1 42,56 L 22,56 A 3,3 0 0 1 19,53 Z" fill="url(#tb)" stroke="#3D352D" stroke-width="1.2"/>
  <rect x="13" y="16" width="38" height="4.5" rx="2.2" fill="url(#tl)"/>
  <path d="M 25,16 L 27,12.5 A 2,2 0 0 1 28.7,11.5 L 35.3,11.5 A 2,2 0 0 1 37,12.5 L 39,16" fill="none" stroke="{brass}" stroke-width="1.8" stroke-linecap="round"/>
  <g stroke="{brass}" stroke-opacity="0.65" stroke-width="1.6" stroke-linecap="round">
    <line x1="25" y1="29" x2="26.3" y2="48"/>
    <line x1="32" y1="29" x2="32" y2="48"/>
    <line x1="39" y1="29" x2="37.7" y2="48"/>
  </g>
</svg>
"""

    front_y = 26 if open_style else 22
    front_top = (
        f"M 5,{front_y + 2} A 3,3 0 0 1 8,{front_y} L 56,{front_y} A 3,3 0 0 1 59,{front_y + 2} L 56,51 A 4,4 0 0 1 52,55 L 12,55 A 4,4 0 0 1 8,51 Z"
        if open_style
        else f"M 6,{front_y + 3} A 3.5,3.5 0 0 1 9.5,{front_y} L 54.5,{front_y} A 3.5,3.5 0 0 1 58,{front_y + 3} L 58,50 A 4.5,4.5 0 0 1 53.5,54.5 L 10.5,54.5 A 4.5,4.5 0 0 1 6,50 Z"
    )
    sheen_line = (
        f'<path d="M 9,{front_y + 1.1} L 55,{front_y + 1.1}" stroke="#FFF4E2" stroke-opacity="0.22" stroke-width="1.1" stroke-linecap="round"/>'
    )
    emblem = f'<g transform="translate(32,{(front_y + 54.5) / 2:.1f})" stroke="{brass}" fill="none" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">{glyph}</g>' if glyph else ""

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="bk" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{brass_light}"/>
      <stop offset="1" stop-color="{brass_dark}"/>
    </linearGradient>
    <linearGradient id="fr" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#28221D"/>
      <stop offset="1" stop-color="#181411"/>
    </linearGradient>
  </defs>
  <!-- Subtle contact shadow -->
  <ellipse cx="32" cy="56" rx="22" ry="2.2" fill="#000000" fill-opacity="0.32"/>
  <!-- Antique Brass back plate + tab -->
  <path d="M 7,15 A 4,4 0 0 1 11,11 L 24.5,11 A 3,3 0 0 1 26.8,12.1 L 29.8,15.8 L 53,15.8 A 4,4 0 0 1 57,19.8 L 57,49 A 4,4 0 0 1 53,53 L 11,53 A 4,4 0 0 1 7,49 Z" fill="url(#bk)"/>
  <path d="M 11,12 L 24.2,12 L 27.6,16.2 L 53,16.2" fill="none" stroke="#FFF4E2" stroke-opacity="0.38" stroke-width="0.9"/>
  <!-- Recessed dark groove -->
  <rect x="7.5" y="{front_y - 2.2}" width="49" height="4" rx="1.5" fill="{bg['void']}" fill-opacity="0.55"/>
  <!-- Machined Espresso front plate -->
  <path d="{front_top}" fill="url(#fr)" stroke="#3B332B" stroke-width="1.05"/>
  {sheen_line}
  <path d="M 11,53.5 L 53,53.5" stroke="{brass}" stroke-opacity="0.16" stroke-width="0.9"/>
  {emblem}
</svg>
"""


def make_mimetype_svg(t: dict, label: str, accent: str, glyph: str = "") -> str:
    """Machined dark-espresso document card with folded Antique Brass corner and subtle emblem."""
    bg = t["colors"]["bg"]
    fg = t["colors"]["fg"]
    bd = t["colors"]["border"]
    badge_el = (
        f'<rect x="15" y="38" width="34" height="13" rx="3" fill="{accent}" fill-opacity="0.18" stroke="{accent}" stroke-opacity="0.50" stroke-width="0.9"/>'
        f'<text x="32" y="47.5" text-anchor="middle" fill="{accent}" font-family="JetBrainsMono Nerd Font, monospace" font-size="8.2" font-weight="700">{label}</text>'
        if label else ""
    )
    glyph_el = (
        f'<g transform="translate(32,26)" stroke="{accent}" fill="none" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">{glyph}</g>'
        if glyph else ""
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="doc-bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#25201B"/>
      <stop offset="1" stop-color="#171310"/>
    </linearGradient>
    <linearGradient id="doc-fold" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{accent}" stop-opacity="0.72"/>
      <stop offset="1" stop-color="{accent}" stop-opacity="0.34"/>
    </linearGradient>
  </defs>
  <ellipse cx="32" cy="57.5" rx="18" ry="2" fill="#000000" fill-opacity="0.32"/>
  <path d="M 15,6 L 40,6 L 51,17 L 51,52 A 4,4 0 0 1 47,56 L 15,56 A 4,4 0 0 1 11,52 L 11,10 A 4,4 0 0 1 15,6 Z"
        fill="url(#doc-bg)" stroke="{bd['outerStrong']}" stroke-width="1.1"/>
  <path d="M 15,7.2 L 39.5,7.2" stroke="{fg['primary']}" stroke-opacity="0.16" stroke-width="0.9" stroke-linecap="round"/>
  <path d="M 40,6 L 40,14 A 3,3 0 0 0 43,17 L 51,17 Z" fill="url(#doc-fold)"/>
  <path d="M 40,6 L 51,17" stroke="{bg['void']}" stroke-opacity="0.35" stroke-width="0.8"/>
  {glyph_el}
  {badge_el}
</svg>
"""


def build_icons(t: dict) -> None:
    icon_root = DIST / "icons" / t["meta"]["iconTheme"]
    places = icon_root / "scalable" / "places"
    mimes = icon_root / "scalable" / "mimetypes"
    places.mkdir(parents=True, exist_ok=True)
    mimes.mkdir(parents=True, exist_ok=True)
    c = t["colors"]
    brass = c["accent"]["brass"]
    sage = c["semantic"]["sage"]
    terra = c["semantic"]["terracotta"]
    ochre = c["semantic"]["ochre"]
    slate = c["semantic"]["link"]
    violet = c["semantic"]["visited"]
    stone = c["fg"]["secondary"]

    index_theme = f"""[Icon Theme]
Name={t['meta']['iconName']}
Comment=Minimal dark espresso folders, file icons, and Phosphor Light status glyphs
Inherits=Papirus-Dark,breeze-dark,hicolor
Directories=scalable/places,scalable/mimetypes,scalable/status

[scalable/places]
Size=64
MinSize=16
MaxSize=256
Type=Scalable
Context=Places

[scalable/mimetypes]
Size=64
MinSize=16
MaxSize=256
Type=Scalable
Context=MimeTypes

[scalable/status]
Size=22
MinSize=16
MaxSize=64
Type=Scalable
Context=Status
"""
    write_text(icon_root / "index.theme", index_theme)

    glyphs = {
        "folder": "",
        "folder-open": "",
        "inode-directory": "",
        "folder-home": '<path d="M -8,1 L 0,-7 L 8,1 M -5.5,-1 L -5.5,7 L 5.5,7 L 5.5,-1"/>',
        "user-home": '<path d="M -8,1 L 0,-7 L 8,1 M -5.5,-1 L -5.5,7 L 5.5,7 L 5.5,-1"/>',
        "folder-documents": '<path d="M -5.5,-7.5 L 2,-7.5 L 6,-3.5 L 6,7.5 L -5.5,7.5 Z"/><path d="M 2,-7.5 L 2,-3.5 L 6,-3.5 M -2.5,1 L 3,1 M -2.5,4 L 1.5,4"/>',
        "folder-text": '<path d="M -5.5,-6 L 5.5,-6 M -5.5,-2 L 5.5,-2 M -5.5,2 L 3.5,2 M -5.5,6 L 1.5,6"/>',
        "folder-download": '<path d="M 0,-7 L 0,4.5 M -4.5,0.5 L 0,5 L 4.5,0.5 M -6.5,7.5 L 6.5,7.5"/>',
        "folder-downloads": '<path d="M 0,-7 L 0,4.5 M -4.5,0.5 L 0,5 L 4.5,0.5 M -6.5,7.5 L 6.5,7.5"/>',
        "folder-pictures": '<rect x="-7" y="-5.5" width="14" height="11" rx="1.8"/><circle cx="-3" cy="-2" r="1.2" fill="' + brass + '" stroke="none"/><path d="M -6,4.5 L -2,0.5 L 1,3.2 L 3.5,1 L 6.5,4.5"/>',
        "folder-images": '<rect x="-7" y="-5.5" width="14" height="11" rx="1.8"/><circle cx="-3" cy="-2" r="1.2" fill="' + brass + '" stroke="none"/><path d="M -6,4.5 L -2,0.5 L 1,3.2 L 3.5,1 L 6.5,4.5"/>',
        "folder-image": '<rect x="-7" y="-5.5" width="14" height="11" rx="1.8"/><circle cx="-3" cy="-2" r="1.2" fill="' + brass + '" stroke="none"/><path d="M -6,4.5 L -2,0.5 L 1,3.2 L 3.5,1 L 6.5,4.5"/>',
        "folder-music": '<path d="M -3,5 L -3,-5.5 L 6,-7.5 L 6,3"/><circle cx="-5" cy="5.5" r="2.2"/><circle cx="4" cy="3.5" r="2.2"/>',
        "folder-sound": '<path d="M -3,5 L -3,-5.5 L 6,-7.5 L 6,3"/><circle cx="-5" cy="5.5" r="2.2"/><circle cx="4" cy="3.5" r="2.2"/>',
        "folder-videos": '<rect x="-7" y="-5.5" width="14" height="11" rx="2"/><path d="M -2,-2.6 L 3.5,0 L -2,2.6 Z" fill="' + brass + '" stroke="none"/>',
        "folder-video": '<rect x="-7" y="-5.5" width="14" height="11" rx="2"/><path d="M -2,-2.6 L 3.5,0 L -2,2.6 Z" fill="' + brass + '" stroke="none"/>',
        "folder-code": '<path d="M -3.5,-4 L -7.5,0 L -3.5,4 M 3.5,-4 L 7.5,0 L 3.5,4 M 1.4,-6 L -1.4,6"/>',
        "folder-development": '<path d="M -3.5,-4 L -7.5,0 L -3.5,4 M 3.5,-4 L 7.5,0 L 3.5,4 M 1.4,-6 L -1.4,6"/>',
        "folder-projects": '<rect x="-7" y="-6" width="6" height="5.5" rx="1"/><rect x="1" y="-6" width="6" height="5.5" rx="1"/><rect x="-7" y="1.5" width="6" height="5" rx="1"/><rect x="1" y="1.5" width="6" height="5" rx="1"/>',
        "folder-script": '<path d="M -6,-4 L -2,0 L -6,4 M 0,4 L 6,4"/>',
        "folder-git": '<circle cx="-4" cy="-5" r="2"/><circle cx="-4" cy="5.5" r="2"/><circle cx="5" cy="-1" r="2"/><path d="M -4,-3 L -4,3.5 M -2,0 C 1,0 2,0 3,-1"/>',
        "folder-github": '<circle cx="0" cy="0" r="7"/><path d="M -2.5,5.5 L -2.5,3 C -4.8,3.4 -5.3,1.8 -5.3,1.8 M 2.5,5.5 L 2.5,3 C 2.5,1.8 1.9,1.2 1.9,1.2 M -3,-2.5 C -3,-4 -2,-5 -1.5,-5 M 3,-2.5 C 3,-4 2,-5 1.5,-5"/>',
        "folder-android": '<path d="M -6,2 A 6,5.5 0 0 1 6,2 Z M -4,-3 L -6,-6 M 4,-3 L 6,-6 M -2.2,-0.5 L -2.2,-0.4 M 2.2,-0.5 L 2.2,-0.4"/><path d="M -6,2 L -6,6 M 6,2 L 6,6"/>',
        "folder-docker": '<rect x="-6.5" y="-1" width="3.5" height="3" rx="0.4"/><rect x="-2" y="-1" width="3.5" height="3" rx="0.4"/><rect x="2.5" y="-1" width="3.5" height="3" rx="0.4"/><rect x="-2" y="-5" width="3.5" height="3" rx="0.4"/><path d="M -8,3.5 L 8,3.5 C 7.5,6.5 4,7.5 -2,7.5 C -6,7.5 -7.8,5.8 -8,3.5 Z"/>',
        "folder-cloud": '<path d="M -4.5,5.5 L 5,5.5 A 3.5,3.5 0 0 0 4.5,-1.5 A 4.8,4.8 0 0 0 -4.3,-0.5 A 3,3 0 0 0 -4.5,5.5 Z"/>',
        "folder-remote": '<circle cx="0" cy="0" r="6.8"/><path d="M -6.8,0 L 6.8,0 M 0,-6.8 C 2.8,-3.5 2.8,3.5 0,6.8 M 0,-6.8 C -2.8,-3.5 -2.8,3.5 0,6.8"/>',
        "folder-remote-open": '<circle cx="0" cy="0" r="6.8"/><path d="M -6.8,0 L 6.8,0 M 0,-6.8 C 2.8,-3.5 2.8,3.5 0,6.8 M 0,-6.8 C -2.8,-3.5 -2.8,3.5 0,6.8"/>',
        "network-workgroup": '<circle cx="0" cy="0" r="6.8"/><path d="M -6.8,0 L 6.8,0 M 0,-6.8 C 2.8,-3.5 2.8,3.5 0,6.8 M 0,-6.8 C -2.8,-3.5 -2.8,3.5 0,6.8"/>',
        "folder-desktop": '<rect x="-7.5" y="-5.5" width="15" height="9.5" rx="1.5"/><path d="M -3.5,6.5 L 3.5,6.5 M 0,4 L 0,6.5"/>',
        "user-desktop": '<rect x="-7.5" y="-5.5" width="15" height="9.5" rx="1.5"/><path d="M -3.5,6.5 L 3.5,6.5 M 0,4 L 0,6.5"/>',
        "folder-favorites": '<path d="M 0,-7 L 2.1,-2.3 L 7.2,-1.8 L 3.4,1.6 L 4.5,6.6 L 0,4 L -4.5,6.6 L -3.4,1.6 L -7.2,-1.8 L -2.1,-2.3 Z"/>',
        "folder-bookmark": '<path d="M -4.5,-6.5 L 4.5,-6.5 L 4.5,6.5 L 0,3.2 L -4.5,6.5 Z"/>',
        "folder-bookmarks": '<path d="M -4.5,-6.5 L 4.5,-6.5 L 4.5,6.5 L 0,3.2 L -4.5,6.5 Z"/>',
        "folder-notes": '<rect x="-5.5" y="-6.5" width="11" height="13" rx="1.4"/><path d="M -2.5,-2.5 L 2.5,-2.5 M -2.5,1 L 2.5,1 M -2.5,4 L 0.5,4"/>',
        "folder-books": '<path d="M -5.5,-5.5 A 2,2 0 0 1 -3.5,-7 L 5,-7 L 5,5 L -3.5,5 A 2,2 0 0 0 -5.5,7 Z"/><path d="M -5.5,-5.5 L -5.5,7 A 1.5,1.5 0 0 0 -3.5,7.5 L 5,7.5"/>',
        "folder-games": '<rect x="-7.5" y="-3.8" width="15" height="8" rx="3.8"/><path d="M -4.2,0.2 L -1.2,0.2 M -2.7,-1.3 L -2.7,1.7"/><circle cx="3.2" cy="-0.8" r="0.8" fill="' + brass + '" stroke="none"/><circle cx="4.8" cy="1" r="0.8" fill="' + brass + '" stroke="none"/>',
        "folder-templates": '<rect x="-6.5" y="-6.5" width="13" height="13" rx="1.8" stroke-dasharray="2.6,2"/>',
        "folder-publicshare": '<circle cx="4.5" cy="-4.5" r="2"/><circle cx="-4.5" cy="0" r="2"/><circle cx="4.5" cy="4.5" r="2"/><path d="M -2.6,-1 L 2.6,-3.5 M -2.6,1 L 2.6,3.5"/>',
        "folder-tar": '<rect x="-6" y="-6" width="12" height="12" rx="1.8"/><path d="M 0,-6 L 0,6 M -2.5,-2.5 L 2.5,-2.5 M -2.5,0.5 L 2.5,0.5 M -2.5,3.5 L 2.5,3.5"/>',
    }
    for name, glyph in glyphs.items():
        svg = make_folder_svg(t, glyph=glyph, open_style=(name in ("folder-open", "folder-remote-open")))
        write_text(places / f"{name}.svg", svg)
    write_text(places / "user-trash.svg", make_folder_svg(t, variant="trash"))
    write_text(places / "user-trash-full.svg", make_folder_svg(t, variant="trash-full"))

    # Crisp dark-espresso mimetype cards
    lines_g = '<path d="M -8,-4 L 8,-4 M -8,0 L 8,0 M -8,4 L 2,4"/>'
    code_g = '<path d="M -4,-4 L -8,0 L -4,4 M 4,-4 L 8,0 L 4,4 M 1.5,-5.5 L -1.5,5.5"/>'
    img_g = '<rect x="-8" y="-5.5" width="16" height="11" rx="1.5"/><circle cx="-3.5" cy="-1.5" r="1.4" fill="' + brass + '" stroke="none"/><path d="M -6.5,4 L -2,0 L 1.5,3 L 4,0.8 L 7,4"/>'
    aud_g = '<path d="M -3,4 L -3,-5 L 5.5,-7 L 5.5,2.5"/><circle cx="-5" cy="4.5" r="2"/><circle cx="3.5" cy="3" r="2"/>'
    vid_g = '<rect x="-8" y="-5.5" width="16" height="11" rx="2"/><path d="M -2,-2.8 L 4,0 L -2,2.8 Z" fill="' + slate + '" stroke="none"/>'
    zip_g = '<path d="M 0,-7 L 0,7 M -3,-4.5 L 3,-4.5 M -3,-1 L 3,-1 M -3,2.5 L 3,2.5"/><rect x="-3.5" y="4.5" width="7" height="3.2" rx="1"/>'
    sh_g = '<path d="M -7,-4 L -2.5,0 L -7,4 M 0,4 L 7,4"/>'
    sheet_g = '<rect x="-7.5" y="-5.5" width="15" height="11" rx="1.2"/><path d="M -7.5,-1.5 L 7.5,-1.5 M -7.5,2 L 7.5,2 M -2,-5.5 L -2,5.5 M 3,-5.5 L 3,5.5"/>'

    mime_defs = {
        "text-plain": ("TXT", stone, lines_g),
        "text-markdown": ("MD", brass, lines_g),
        "text-x-python": ("PY", sage, code_g),
        "text-x-python3": ("PY", sage, code_g),
        "text-x-script": ("SH", sage, sh_g),
        "application-x-shellscript": ("SH", sage, sh_g),
        "application-x-executable": ("BIN", ochre, sh_g),
        "text-html": ("HTML", terra, code_g),
        "text-css": ("CSS", slate, code_g),
        "text-xml": ("XML", ochre, code_g),
        "text-x-csrc": ("C", slate, code_g),
        "text-x-c++src": ("C++", slate, code_g),
        "application-json": ("JSON", brass, code_g),
        "application-toml": ("TOML", ochre, lines_g),
        "application-javascript": ("JS", brass, code_g),
        "application-pdf": ("PDF", terra, lines_g),
        "application-zip": ("ZIP", ochre, zip_g),
        "application-x-compressed-tar": ("TAR", ochre, zip_g),
        "image-x-generic": ("IMG", brass, img_g),
        "image-png": ("PNG", brass, img_g),
        "image-jpeg": ("JPG", brass, img_g),
        "audio-x-generic": ("AUD", violet, aud_g),
        "video-x-generic": ("VID", slate, vid_g),
        "x-office-document": ("DOC", slate, lines_g),
        "x-office-spreadsheet": ("XLS", sage, sheet_g),
        "x-office-presentation": ("PPT", terra, img_g),
    }
    for mname, (lbl, acc, gl) in mime_defs.items():
        write_text(mimes / f"{mname}.svg", make_mimetype_svg(t, lbl, acc, gl))

    build_phosphor_icons(t)


def _phosphor_inner(name: str) -> str:
    """Extract inner SVG path markup from a vendored Phosphor Light 256x256 icon."""
    p = ROOT / "vendor" / "phosphor-light" / f"{name}.svg"
    txt = p.read_text(encoding="utf-8")
    m = re.search(r'<svg[^>]*>(.*)</svg>', txt, re.DOTALL)
    return m.group(1).strip() if m else ""


def _make_status_svg(t: dict, ph_name: str, color_hex: str, css_class: str = "ColorScheme-Text") -> str:
    inner = _phosphor_inner(ph_name)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 22 22">
  <defs>{_color_scheme_style(t)}</defs>
  <rect width="22" height="22" fill="none" stroke="none"/>
  <g transform="translate(2,2) scale({18 / 256:.6f})" class="{css_class}" fill="{color_hex}">
    {inner}
  </g>
</svg>
"""


def _make_plasma_icon_sheet(t: dict, entries: list[tuple[str, str, int, str]]) -> str:
    """Build a multi-ID Plasma desktoptheme/icons/*.svgz sheet from Phosphor Light glyphs.
    Each entry: (element_id, phosphor_name, box_size, color_hex)
    """
    groups = []
    x = 0
    max_h = 0
    for eid, ph_name, size, col in entries:
        pad = 2 if size >= 22 else 1
        sc = (size - 2 * pad) / 256.0
        inner = _phosphor_inner(ph_name)
        groups.append(
            f'  <g id="{eid}" transform="translate({x},0)">'
            f'<rect width="{size}" height="{size}" fill="none" stroke="none"/>'
            f'<g transform="translate({pad},{pad}) scale({sc:.6f})" fill="{col}">{inner}</g>'
            f'</g>'
        )
        x += size + 4
        max_h = max(max_h, size)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{x}" height="{max_h}" viewBox="0 0 {x} {max_h}">
  <defs>{_color_scheme_style(t)}</defs>
{chr(10).join(groups)}
</svg>
"""


def build_phosphor_icons(t: dict) -> None:
    """Populate AtelierEspresso-Icons/scalable/status and Plasma desktoptheme/icons/ with Phosphor Light (MIT)."""
    c = t["colors"]
    iv = c["fg"]["primary"]
    stone = c["fg"]["secondary"]
    muted = c["fg"]["muted"]
    brass = c["accent"]["brass"]
    sage = c["semantic"]["sage"]
    terra = c["semantic"]["terracotta"]
    ochre = c["semantic"]["ochre"]

    status_dir = DIST / "icons" / t["meta"]["iconTheme"] / "scalable" / "status"
    status_dir.mkdir(parents=True, exist_ok=True)
    status_map = {
        # Volume (full 100% opacity, muted speaker in Smoked Terracotta so it never vanishes!)
        "audio-volume-muted-symbolic": ("speaker-slash-light", terra, "ColorScheme-NegativeText"),
        "audio-volume-muted": ("speaker-slash-light", terra, "ColorScheme-NegativeText"),
        "audio-volume-muted-panel": ("speaker-slash-light", terra, "ColorScheme-NegativeText"),
        "audio-volume-off": ("speaker-none-light", stone, "ColorScheme-Text"),
        "audio-volume-low-symbolic": ("speaker-low-light", iv, "ColorScheme-Text"),
        "audio-volume-low": ("speaker-low-light", iv, "ColorScheme-Text"),
        "audio-volume-low-panel": ("speaker-low-light", iv, "ColorScheme-Text"),
        "audio-volume-medium-symbolic": ("speaker-high-light", iv, "ColorScheme-Text"),
        "audio-volume-medium": ("speaker-high-light", iv, "ColorScheme-Text"),
        "audio-volume-medium-panel": ("speaker-high-light", iv, "ColorScheme-Text"),
        "audio-volume-high-symbolic": ("speaker-high-light", iv, "ColorScheme-Text"),
        "audio-volume-high": ("speaker-high-light", iv, "ColorScheme-Text"),
        "audio-volume-high-panel": ("speaker-high-light", iv, "ColorScheme-Text"),
        "audio-volume-high-warning": ("speaker-high-light", ochre, "ColorScheme-NeutralText"),
        "audio-volume-high-danger": ("speaker-high-light", terra, "ColorScheme-NegativeText"),
        "audio-input-microphone-symbolic": ("microphone-light", iv, "ColorScheme-Text"),
        "audio-input-microphone-muted-symbolic": ("microphone-slash-light", terra, "ColorScheme-NegativeText"),
        "audio-input-microphone-muted": ("microphone-slash-light", terra, "ColorScheme-NegativeText"),
        # Clipboard
        "klipper-symbolic": ("clipboard-text-light", iv, "ColorScheme-Text"),
        "klipper": ("clipboard-text-light", iv, "ColorScheme-Text"),
        # Notifications
        "notification-empty": ("bell-light", iv, "ColorScheme-Text"),
        "notification-inactive": ("bell-light", stone, "ColorScheme-Text"),
        "notification-active": ("bell-ringing-light", brass, "ColorScheme-Highlight"),
        "notification-disabled": ("bell-slash-light", muted, "ColorScheme-Text"),
        "preferences-desktop-notification": ("bell-light", iv, "ColorScheme-Text"),
        # Network
        "network-wired-activated-symbolic": ("network-light", iv, "ColorScheme-Text"),
        "network-wired-symbolic": ("network-light", iv, "ColorScheme-Text"),
        "network-wired": ("network-light", iv, "ColorScheme-Text"),
        "network-wireless-signal-excellent-symbolic": ("wifi-high-light", iv, "ColorScheme-Text"),
        "network-wireless-100": ("wifi-high-light", iv, "ColorScheme-Text"),
        "network-wireless-signal-good-symbolic": ("wifi-medium-light", iv, "ColorScheme-Text"),
        "network-wireless-60": ("wifi-medium-light", iv, "ColorScheme-Text"),
        "network-wireless-signal-weak-symbolic": ("wifi-low-light", ochre, "ColorScheme-NeutralText"),
        "network-wireless-20": ("wifi-low-light", ochre, "ColorScheme-NeutralText"),
        "network-wireless-disconnected-symbolic": ("wifi-slash-light", terra, "ColorScheme-NegativeText"),
        # Bluetooth
        "preferences-system-bluetooth-symbolic": ("bluetooth-light", iv, "ColorScheme-Text"),
        "network-bluetooth-symbolic": ("bluetooth-light", iv, "ColorScheme-Text"),
        "preferences-system-bluetooth-activated-symbolic": ("bluetooth-connected-light", brass, "ColorScheme-Highlight"),
        "network-bluetooth-activated-symbolic": ("bluetooth-connected-light", brass, "ColorScheme-Highlight"),
        "preferences-system-bluetooth-inactive-symbolic": ("bluetooth-slash-light", muted, "ColorScheme-Text"),
        # KDE Connect, Brightness, Camera, Printer, Vault, Battery
        "kdeconnect-tray-symbolic": ("device-mobile-light", iv, "ColorScheme-Text"),
        "kdeconnect": ("device-mobile-light", iv, "ColorScheme-Text"),
        "brightness-high": ("sun-light", iv, "ColorScheme-Text"),
        "brightness-low": ("sun-dim-light", stone, "ColorScheme-Text"),
        "camera-on": ("camera-light", iv, "ColorScheme-Text"),
        "printer-symbolic": ("printer-light", iv, "ColorScheme-Text"),
        "plasmavault": ("vault-light", brass, "ColorScheme-Highlight"),
        "battery-full": ("battery-full-light", sage, "ColorScheme-PositiveText"),
        "battery-100": ("battery-full-light", sage, "ColorScheme-PositiveText"),
        "battery-good": ("battery-high-light", iv, "ColorScheme-Text"),
        "battery-080": ("battery-high-light", iv, "ColorScheme-Text"),
        "battery-low": ("battery-low-light", ochre, "ColorScheme-NeutralText"),
        "battery-040": ("battery-low-light", ochre, "ColorScheme-NeutralText"),
        "battery-caution": ("battery-warning-light", terra, "ColorScheme-NegativeText"),
        "battery-charging": ("battery-charging-light", sage, "ColorScheme-PositiveText"),
        "battery-100-charging": ("battery-charging-light", sage, "ColorScheme-PositiveText"),
    }
    for icon_name, (ph_name, col, cls) in status_map.items():
        write_text(status_dir / f"{icon_name}.svg", _make_status_svg(t, ph_name, col, cls))

    # Plasma Desktop Theme icon sheets (takes priority in system tray!)
    pt_icons = DIST / "plasma" / "desktoptheme" / t["meta"]["id"] / "icons"
    write_svgz(
        pt_icons / "audio.svgz",
        _make_plasma_icon_sheet(t, [
            ("audio-volume-high", "speaker-high-light", 22, iv),
            ("audio-volume-medium", "speaker-high-light", 22, iv),
            ("audio-volume-low", "speaker-low-light", 22, iv),
            ("audio-volume-muted", "speaker-slash-light", 22, terra),
            ("audio-volume-high-warning", "speaker-high-light", 22, ochre),
            ("audio-volume-high-danger", "speaker-high-light", 22, terra),
            ("16-16-audio-volume-high", "speaker-high-light", 16, iv),
            ("16-16-audio-volume-medium", "speaker-high-light", 16, iv),
            ("16-16-audio-volume-low", "speaker-low-light", 16, iv),
            ("16-16-audio-volume-muted", "speaker-slash-light", 16, terra),
            ("16-16-audio-volume-high-warning", "speaker-high-light", 16, ochre),
            ("16-16-audio-volume-high-danger", "speaker-high-light", 16, terra),
        ]),
    )
    write_svgz(
        pt_icons / "klipper.svgz",
        _make_plasma_icon_sheet(t, [
            ("klipper", "clipboard-text-light", 22, iv),
            ("22-22-klipper", "clipboard-text-light", 22, iv),
        ]),
    )
    write_svgz(
        pt_icons / "notification.svgz",
        _make_plasma_icon_sheet(t, [
            ("notification-empty", "bell-light", 22, iv),
            ("notification-inactive", "bell-light", 22, stone),
            ("notification-active", "bell-ringing-light", 22, brass),
            ("notification-disabled", "bell-slash-light", 22, muted),
            ("notification-progress-active", "bell-ringing-light", 22, brass),
            ("notification-progress-inactive", "bell-light", 22, stone),
        ]),
    )
    write_svgz(
        pt_icons / "kdeconnect.svgz",
        _make_plasma_icon_sheet(t, [
            ("kdeconnect", "device-mobile-light", 22, iv),
            ("22-22-kdeconnect", "device-mobile-light", 22, iv),
            ("16-16-kdeconnect", "device-mobile-light", 16, iv),
        ]),
    )


# ---------------------------------------------------------------------------
# 6. GTK3/4 Overlay Stylesheet
# ---------------------------------------------------------------------------

def make_gtk_css(t: dict) -> str:
    c = t["colors"]
    bg, bd, ac, fg = c["bg"], c["border"], c["accent"], c["fg"]
    return f"""/* Atelier Espresso — subtle GTK3/4 layer on top of KDE colors.css */
scrollbar, scrollbar trough {{
  background-color: transparent;
  border: none;
}}

scrollbar slider {{
  background-color: alpha({fg['secondary']}, 0.24);
  border-radius: 999px;
  min-width: 6px;
  min-height: 6px;
  margin: 2px;
  border: none;
}}

scrollbar slider:hover {{
  background-color: alpha({ac['brass']}, 0.65);
}}

popover, popover.background, menu, .context-menu {{
  border-radius: 12px;
  border: 1px solid alpha({bd['glassOuterHex']}, 0.10);
  background-color: alpha({bg['glassMenu']}, 0.94);
}}

entry:focus, textview:focus, button:focus-visible {{
  outline: 1px solid alpha({ac['brass']}, 0.72);
  outline-offset: -1px;
}}

selection {{
  background-color: {ac['brass']};
  color: {fg['onAccent']};
}}
"""


# ---------------------------------------------------------------------------
# 6b. Companion App & Shell Themes (VS Code, Zed, Powerlevel10k, Starship)
# ---------------------------------------------------------------------------

def build_app_themes(t: dict) -> None:
    c = t["colors"]
    bg, bd, fg, ac, sm, tm = c["bg"], c["border"], c["fg"], c["accent"], c["semantic"], c["terminal"]
    name = t["meta"]["name"]
    version = t["meta"]["version"]
    apps = DIST / "apps"

    # --- VS Code Local Theme Extension ---
    vsc_dir = apps / "vscode" / "atelier-espresso-theme"
    vsc_pkg = {
        "name": "atelier-espresso-theme",
        "displayName": name,
        "description": "Editorial Dark Espresso theme with Antique Brass and Muted Sage accents.",
        "version": version,
        "publisher": "atelier-espresso",
        "license": "MIT",
        "engines": {"vscode": "^1.75.0"},
        "categories": ["Themes"],
        "contributes": {
            "themes": [
                {
                    "label": name,
                    "uiTheme": "vs-dark",
                    "path": "./themes/atelier-espresso-color-theme.json",
                }
            ]
        },
    }
    vsc_theme = {
        "name": name,
        "type": "dark",
        "semanticHighlighting": True,
        "colors": {
            "focusBorder": f"{ac['brass']}99",
            "foreground": fg["primary"],
            "disabledForeground": fg["muted"],
            "descriptionForeground": fg["secondary"],
            "errorForeground": sm["terracotta"],
            "selection.background": f"{ac['brass']}44",
            "window.activeBorder": ac["brass"],
            "window.inactiveBorder": bd["outer"],
            "titleBar.activeBackground": bg["titleActive"],
            "titleBar.activeForeground": fg["primary"],
            "titleBar.inactiveBackground": bg["titleInactive"],
            "titleBar.inactiveForeground": fg["titleInactive"],
            "titleBar.border": bd["subtle"],
            "activityBar.background": bg["void"],
            "activityBar.foreground": fg["primary"],
            "activityBar.inactiveForeground": fg["muted"],
            "activityBar.border": bd["subtle"],
            "activityBar.activeBorder": ac["brass"],
            "activityBarBadge.background": ac["brass"],
            "activityBarBadge.foreground": fg["onAccent"],
            "sideBar.background": bg["canvasAlt"],
            "sideBar.foreground": fg["secondary"],
            "sideBar.border": bd["subtle"],
            "sideBarTitle.foreground": fg["primary"],
            "sideBarSectionHeader.background": bg["surface"],
            "sideBarSectionHeader.foreground": fg["primary"],
            "sideBarSectionHeader.border": bd["subtle"],
            "list.activeSelectionBackground": f"{ac['brass']}2B",
            "list.activeSelectionForeground": fg["primary"],
            "list.inactiveSelectionBackground": bg["surfaceHover"],
            "list.inactiveSelectionForeground": fg["primary"],
            "list.hoverBackground": bg["surfaceHover"],
            "list.highlightForeground": ac["brass"],
            "editor.background": bg["canvas"],
            "editor.foreground": fg["primary"],
            "editor.lineHighlightBackground": f"{bg['surface']}AA",
            "editor.selectionBackground": f"{ac['brass']}3A",
            "editor.inactiveSelectionBackground": f"{ac['brass']}1F",
            "editor.wordHighlightBackground": f"{sm['sage']}24",
            "editor.findMatchBackground": f"{ac['brass']}52",
            "editor.findMatchHighlightBackground": f"{sm['ochre']}2A",
            "editorCursor.foreground": ac["brass"],
            "editorLineNumber.foreground": fg["muted"],
            "editorLineNumber.activeForeground": ac["brass"],
            "editorIndentGuide.background1": bd["subtle"],
            "editorIndentGuide.activeBackground1": bd["outerStrong"],
            "editorWhitespace.foreground": "#2D2722",
            "editorGroup.border": bd["subtle"],
            "editorGroupHeader.tabsBackground": bg["void"],
            "editorGroupHeader.tabsBorder": bd["subtle"],
            "tab.activeBackground": bg["canvas"],
            "tab.activeForeground": fg["primary"],
            "tab.activeBorderTop": ac["brass"],
            "tab.inactiveBackground": bg["void"],
            "tab.inactiveForeground": fg["muted"],
            "tab.hoverBackground": bg["surface"],
            "tab.border": bd["subtle"],
            "panel.background": "#100E0C",
            "panel.border": bd["subtle"],
            "panelTitle.activeBorder": ac["brass"],
            "panelTitle.activeForeground": fg["primary"],
            "panelTitle.inactiveForeground": fg["muted"],
            "statusBar.background": bg["void"],
            "statusBar.foreground": fg["secondary"],
            "statusBar.border": bd["subtle"],
            "statusBar.debuggingBackground": sm["terracotta"],
            "statusBar.debuggingForeground": fg["onAccent"],
            "statusBar.noFolderBackground": bg["void"],
            "button.background": ac["brass"],
            "button.foreground": fg["onAccent"],
            "button.hoverBackground": ac["brassHover"],
            "button.secondaryBackground": bg["surface"],
            "button.secondaryForeground": fg["primary"],
            "button.secondaryHoverBackground": bg["surfaceHover"],
            "input.background": bg["surface"],
            "input.foreground": fg["primary"],
            "input.border": bd["outer"],
            "input.placeholderForeground": fg["muted"],
            "dropdown.background": bg["surface"],
            "dropdown.foreground": fg["primary"],
            "dropdown.border": bd["outer"],
            "menu.background": bg["glassMenu"],
            "menu.foreground": fg["primary"],
            "menu.selectionBackground": f"{ac['brass']}2E",
            "menu.selectionForeground": fg["primary"],
            "menu.separatorBackground": bd["subtle"],
            "scrollbarSlider.background": f"{fg['secondary']}28",
            "scrollbarSlider.hoverBackground": f"{ac['brass']}66",
            "scrollbarSlider.activeBackground": f"{ac['brass']}99",
            "badge.background": ac["brass"],
            "badge.foreground": fg["onAccent"],
            "progressBar.background": ac["brass"],
            "gitDecoration.addedResourceForeground": sm["sage"],
            "gitDecoration.modifiedResourceForeground": ac["brass"],
            "gitDecoration.deletedResourceForeground": sm["terracotta"],
            "gitDecoration.untrackedResourceForeground": sm["sage"],
            "gitDecoration.ignoredResourceForeground": fg["muted"],
            "gitDecoration.conflictingResourceForeground": sm["ochre"],
            "editorError.foreground": sm["terracotta"],
            "editorWarning.foreground": sm["ochre"],
            "editorInfo.foreground": sm["link"],
            "editorGutter.addedBackground": sm["sage"],
            "editorGutter.modifiedBackground": ac["brass"],
            "editorGutter.deletedBackground": sm["terracotta"],
            "terminal.background": bg["canvas"],
            "terminal.foreground": fg["primary"],
            "terminalCursor.foreground": ac["brass"],
            "terminal.ansiBlack": tm["black"],
            "terminal.ansiRed": tm["red"],
            "terminal.ansiGreen": tm["green"],
            "terminal.ansiYellow": tm["yellow"],
            "terminal.ansiBlue": tm["blue"],
            "terminal.ansiMagenta": tm["magenta"],
            "terminal.ansiCyan": tm["cyan"],
            "terminal.ansiWhite": tm["white"],
            "terminal.ansiBrightBlack": tm["brightBlack"],
            "terminal.ansiBrightRed": tm["brightRed"],
            "terminal.ansiBrightGreen": tm["brightGreen"],
            "terminal.ansiBrightYellow": tm["brightYellow"],
            "terminal.ansiBrightBlue": tm["brightBlue"],
            "terminal.ansiBrightMagenta": tm["brightMagenta"],
            "terminal.ansiBrightCyan": tm["brightCyan"],
            "terminal.ansiBrightWhite": tm["brightWhite"],
        },
        "tokenColors": [
            {"scope": ["comment", "punctuation.definition.comment"], "settings": {"foreground": fg["muted"], "fontStyle": "italic"}},
            {"scope": ["keyword", "storage.type", "storage.modifier", "keyword.control"], "settings": {"foreground": ac["brass"]}},
            {"scope": ["entity.name.function", "support.function", "meta.function-call"], "settings": {"foreground": ac["brassHover"]}},
            {"scope": ["string", "punctuation.definition.string"], "settings": {"foreground": sm["sage"]}},
            {"scope": ["constant.numeric", "constant.language", "constant.character"], "settings": {"foreground": sm["ochre"]}},
            {"scope": ["entity.name.type", "entity.name.class", "support.type", "support.class"], "settings": {"foreground": "#DFBF88"}},
            {"scope": ["variable.parameter", "variable.other.property", "support.variable.property"], "settings": {"foreground": "#D6CEC2"}},
            {"scope": ["entity.name.tag", "keyword.operator.logical", "keyword.operator.assignment"], "settings": {"foreground": sm["terracotta"]}},
            {"scope": ["entity.other.attribute-name", "support.constant"], "settings": {"foreground": sm["link"]}},
            {"scope": ["keyword.operator", "punctuation"], "settings": {"foreground": fg["secondary"]}},
            {"scope": ["markup.heading"], "settings": {"foreground": ac["brass"], "fontStyle": "bold"}},
            {"scope": ["markup.inline.raw", "markup.fenced_code"], "settings": {"foreground": sm["sage"]}},
            {"scope": ["markup.underline.link"], "settings": {"foreground": sm["link"]}},
            {"scope": ["markup.deleted"], "settings": {"foreground": sm["terracotta"]}},
            {"scope": ["markup.inserted"], "settings": {"foreground": sm["sage"]}},
        ],
    }
    write_text(vsc_dir / "package.json", json.dumps(vsc_pkg, indent=2) + "\n")
    write_text(vsc_dir / "themes" / "atelier-espresso-color-theme.json", json.dumps(vsc_theme, indent=2) + "\n")

    # --- Zed Theme Family JSON ---
    zed_theme = {
        "$schema": "https://zed.dev/schema/themes/v0.2.0.json",
        "name": name,
        "author": t["meta"]["author"],
        "themes": [
            {
                "name": name,
                "appearance": "dark",
                "style": {
                    "border": bd["subtle"],
                    "border.variant": bd["outer"],
                    "border.focused": ac["brass"],
                    "border.selected": ac["brass"],
                    "border.transparent": "#00000000",
                    "border.disabled": bd["subtle"],
                    "elevated_surface.background": bg["surface"],
                    "surface.background": bg["canvasAlt"],
                    "background": bg["void"],
                    "element.background": bg["surface"],
                    "element.hover": bg["surfaceHover"],
                    "element.active": bg["surfaceActive"],
                    "element.selected": f"{ac['brass']}2B",
                    "element.disabled": bg["canvasAlt"],
                    "drop_target.background": f"{ac['brass']}24",
                    "ghost_element.background": "#00000000",
                    "ghost_element.hover": bg["surfaceHover"],
                    "ghost_element.active": bg["surfaceActive"],
                    "ghost_element.selected": f"{ac['brass']}2B",
                    "ghost_element.disabled": "#00000000",
                    "text": fg["primary"],
                    "text.muted": fg["secondary"],
                    "text.placeholder": fg["muted"],
                    "text.disabled": fg["muted"],
                    "text.accent": ac["brass"],
                    "icon": fg["secondary"],
                    "icon.muted": fg["muted"],
                    "icon.disabled": fg["muted"],
                    "icon.placeholder": fg["muted"],
                    "icon.accent": ac["brass"],
                    "status_bar.background": bg["void"],
                    "title_bar.background": bg["titleActive"],
                    "title_bar.inactive_background": bg["titleInactive"],
                    "toolbar.background": bg["canvas"],
                    "tab_bar.background": bg["void"],
                    "tab.inactive_background": bg["void"],
                    "tab.active_background": bg["canvas"],
                    "search.match_background": f"{ac['brass']}40",
                    "panel.background": "#100E0C",
                    "panel.focused_border": ac["brass"],
                    "pane.focused_border": f"{ac['brass']}88",
                    "scrollbar.thumb.background": f"{fg['secondary']}30",
                    "scrollbar.thumb.hover_background": f"{ac['brass']}66",
                    "scrollbar.thumb.border": "#00000000",
                    "scrollbar.track.background": "#00000000",
                    "scrollbar.track.border": "#00000000",
                    "editor.foreground": fg["primary"],
                    "editor.background": bg["canvas"],
                    "editor.gutter.background": bg["canvas"],
                    "editor.subheader.background": bg["canvasAlt"],
                    "editor.active_line.background": f"{bg['surface']}AA",
                    "editor.highlighted_line.background": bg["surfaceHover"],
                    "editor.line_number": fg["muted"],
                    "editor.active_line_number": ac["brass"],
                    "editor.invisible": "#2D2722",
                    "editor.wrap_guide": bd["subtle"],
                    "editor.active_wrap_guide": bd["outerStrong"],
                    "editor.document_highlight.read_background": f"{sm['sage']}22",
                    "editor.document_highlight.write_background": f"{ac['brass']}28",
                    "terminal.background": bg["canvas"],
                    "terminal.foreground": fg["primary"],
                    "terminal.bright_foreground": "#F8F3EB",
                    "terminal.dim_foreground": fg["inactive"],
                    "terminal.ansi.black": tm["black"],
                    "terminal.ansi.bright_black": tm["brightBlack"],
                    "terminal.ansi.red": tm["red"],
                    "terminal.ansi.bright_red": tm["brightRed"],
                    "terminal.ansi.green": tm["green"],
                    "terminal.ansi.bright_green": tm["brightGreen"],
                    "terminal.ansi.yellow": tm["yellow"],
                    "terminal.ansi.bright_yellow": tm["brightYellow"],
                    "terminal.ansi.blue": tm["blue"],
                    "terminal.ansi.bright_blue": tm["brightBlue"],
                    "terminal.ansi.magenta": tm["magenta"],
                    "terminal.ansi.bright_magenta": tm["brightMagenta"],
                    "terminal.ansi.cyan": tm["cyan"],
                    "terminal.ansi.bright_cyan": tm["brightCyan"],
                    "terminal.ansi.white": tm["white"],
                    "terminal.ansi.bright_white": tm["brightWhite"],
                    "link_text.hover": ac["brassHover"],
                    "conflict": sm["ochre"],
                    "created": sm["sage"],
                    "deleted": sm["terracotta"],
                    "error": sm["terracotta"],
                    "hidden": fg["muted"],
                    "hint": fg["muted"],
                    "ignored": fg["muted"],
                    "info": sm["link"],
                    "modified": ac["brass"],
                    "predictive": fg["muted"],
                    "renamed": sm["link"],
                    "success": sm["sage"],
                    "unreachable": fg["muted"],
                    "warning": sm["ochre"],
                    "players": [
                        {
                            "cursor": ac["brass"],
                            "background": ac["brass"],
                            "selection": f"{ac['brass']}3A",
                        }
                    ],
                    "syntax": {
                        "attribute": {"color": sm["link"]},
                        "boolean": {"color": sm["ochre"]},
                        "comment": {"color": fg["muted"], "font_style": "italic"},
                        "comment.doc": {"color": fg["inactive"], "font_style": "italic"},
                        "constant": {"color": sm["ochre"]},
                        "constructor": {"color": "#DFBF88"},
                        "emphasis": {"font_style": "italic"},
                        "emphasis.strong": {"font_weight": 700},
                        "function": {"color": ac["brassHover"]},
                        "keyword": {"color": ac["brass"]},
                        "label": {"color": ac["brass"]},
                        "link_text": {"color": sm["link"]},
                        "link_uri": {"color": sm["link"]},
                        "number": {"color": sm["ochre"]},
                        "operator": {"color": fg["secondary"]},
                        "property": {"color": "#D6CEC2"},
                        "punctuation": {"color": fg["secondary"]},
                        "punctuation.bracket": {"color": fg["secondary"]},
                        "punctuation.delimiter": {"color": fg["secondary"]},
                        "string": {"color": sm["sage"]},
                        "string.escape": {"color": sm["ochre"]},
                        "string.regex": {"color": tm["cyan"]},
                        "tag": {"color": sm["terracotta"]},
                        "title": {"color": ac["brass"], "font_weight": 700},
                        "type": {"color": "#DFBF88"},
                        "variable": {"color": fg["primary"]},
                        "variable.special": {"color": sm["terracotta"]},
                    },
                },
            }
        ],
    }
    write_text(apps / "zed" / "atelier-espresso.json", json.dumps(zed_theme, indent=2) + "\n")

    # --- Powerlevel10k zsh color override ---
    p10k_zsh = f"""# Atelier Espresso — Powerlevel10k truecolor override
# Source AFTER ~/.p10k.zsh (or drop into $ZDOTDIR as 65-atelier-espresso-p10k.zsh).
typeset -g POWERLEVEL9K_OS_ICON_BACKGROUND='{bg["surfaceActive"]}'
typeset -g POWERLEVEL9K_OS_ICON_FOREGROUND='{ac["brass"]}'

typeset -g POWERLEVEL9K_DIR_BACKGROUND='{bg["surface"]}'
typeset -g POWERLEVEL9K_DIR_FOREGROUND='{fg["primary"]}'
typeset -g POWERLEVEL9K_DIR_SHORTENED_FOREGROUND='{fg["secondary"]}'
typeset -g POWERLEVEL9K_DIR_ANCHOR_FOREGROUND='{ac["brass"]}'

typeset -g POWERLEVEL9K_VCS_CLEAN_BACKGROUND='{sm["sage"]}'
typeset -g POWERLEVEL9K_VCS_CLEAN_FOREGROUND='{fg["onAccent"]}'
typeset -g POWERLEVEL9K_VCS_MODIFIED_BACKGROUND='{ac["brass"]}'
typeset -g POWERLEVEL9K_VCS_MODIFIED_FOREGROUND='{fg["onAccent"]}'
typeset -g POWERLEVEL9K_VCS_UNTRACKED_BACKGROUND='{sm["ochre"]}'
typeset -g POWERLEVEL9K_VCS_UNTRACKED_FOREGROUND='{fg["onAccent"]}'
typeset -g POWERLEVEL9K_VCS_CONFLICTED_BACKGROUND='{sm["terracotta"]}'
typeset -g POWERLEVEL9K_VCS_CONFLICTED_FOREGROUND='{fg["onAccent"]}'
typeset -g POWERLEVEL9K_VCS_LOADING_BACKGROUND='{bg["surfaceHover"]}'
typeset -g POWERLEVEL9K_VCS_LOADING_FOREGROUND='{fg["secondary"]}'

typeset -g POWERLEVEL9K_PROMPT_CHAR_OK_{{VIINS,VICMD,VIVIS,VIOWR}}_FOREGROUND='{sm["sage"]}'
typeset -g POWERLEVEL9K_PROMPT_CHAR_ERROR_{{VIINS,VICMD,VIVIS,VIOWR}}_FOREGROUND='{sm["terracotta"]}'

typeset -g POWERLEVEL9K_STATUS_OK_BACKGROUND='{bg["surface"]}'
typeset -g POWERLEVEL9K_STATUS_OK_FOREGROUND='{sm["sage"]}'
typeset -g POWERLEVEL9K_STATUS_OK_PIPE_BACKGROUND='{bg["surface"]}'
typeset -g POWERLEVEL9K_STATUS_OK_PIPE_FOREGROUND='{sm["sage"]}'
typeset -g POWERLEVEL9K_STATUS_ERROR_BACKGROUND='{sm["terracotta"]}'
typeset -g POWERLEVEL9K_STATUS_ERROR_FOREGROUND='{fg["onAccent"]}'

typeset -g POWERLEVEL9K_COMMAND_EXECUTION_TIME_BACKGROUND='{bg["surfaceHover"]}'
typeset -g POWERLEVEL9K_COMMAND_EXECUTION_TIME_FOREGROUND='{ac["brassHover"]}'

typeset -g POWERLEVEL9K_CONTEXT_BACKGROUND='{bg["surface"]}'
typeset -g POWERLEVEL9K_CONTEXT_FOREGROUND='{fg["secondary"]}'

typeset -g POWERLEVEL9K_TIME_BACKGROUND='{bg["surfaceActive"]}'
typeset -g POWERLEVEL9K_TIME_FOREGROUND='{fg["primary"]}'
"""
    write_text(apps / "zsh" / "atelier-espresso-p10k.zsh", p10k_zsh)

    # --- Starship prompt preset (optional for public repo users) ---
    starship_toml = f"""# Atelier Espresso — Starship prompt preset
# Copy to ~/.config/starship.toml
format = \"\"\"
$os$directory$git_branch$git_status$cmd_duration
$character\"\"\"

[os]
disabled = false
style = "bg:{bg['surfaceActive']} fg:{ac['brass']}"
format = "[ $symbol ]($style)"

[directory]
style = "bg:{bg['surface']} fg:{fg['primary']}"
format = "[ $path ]($style)"
truncation_length = 3

[git_branch]
style = "bg:{ac['brass']} fg:{fg['onAccent']} bold"
format = "[ $symbol$branch ]($style)"

[git_status]
style = "bg:{sm['sage']} fg:{fg['onAccent']}"
format = "[ $all_status$ahead_behind ]($style)"

[cmd_duration]
style = "fg:{ac['brassHover']}"
format = "[ $duration ]($style)"

[character]
success_symbol = "[❯](bold {sm['sage']})"
error_symbol = "[❯](bold {sm['terracotta']})"
"""
    write_text(apps / "zsh" / "atelier-espresso-starship.toml", starship_toml)

    # --- Plasma Panel Colorizer preset (Hyprland-style floating glass islands) ---
    def pc_color(hx: str, alpha: float, enabled: bool = True) -> dict:
        return {
            "enabled": enabled,
            "sourceType": 0,
            "custom": hx,
            "alpha": alpha,
            "systemColor": "backgroundColor",
            "systemColorSet": "Window",
            "lightnessValue": 0.5,
            "saturationValue": 0.5,
            "lightnessEnabled": False,
            "saturationEnabled": False,
            "followColor": 0,
            "list": [ac["brass"], sm["sage"], sm["ochre"], sm["terracotta"], sm["link"]],
            "animation": {"enabled": False, "interval": 3000, "smoothing": 800},
        }

    pc_bg = pc_color(bg["glassPanel"], 0.86, True)
    pc_bg["gradient"] = {"stops": [{"color": bg["glassPanel"], "position": 0}, {"color": bg["void"], "position": 1}], "orientation": 0}
    pc_bg["image"] = {"source": "", "fillMode": 2}

    pc_preset = {
        "globalSettings": {
            "panel": {
                "normal": {
                    "enabled": True,
                    "blurBehind": False,
                    "backgroundColor": pc_color(bg["glassPanel"], 0.0, False),
                    "foregroundColor": pc_color(fg["primary"], 1.0, False),
                    "radius": {"enabled": False, "corner": {"topLeft": 14, "topRight": 14, "bottomRight": 14, "bottomLeft": 14}},
                    "margin": {"enabled": False, "side": {"top": 0, "bottom": 0, "left": 0, "right": 0}},
                    "padding": {"enabled": True, "side": {"top": 3, "bottom": 3, "left": 10, "right": 10}},
                    "border": {"enabled": False, "customSides": False, "width": 0, "color": pc_color(ac["brass"], 0.25, False)},
                    "borderSecondary": {"enabled": False, "customSides": False, "width": 0, "color": pc_color(ac["brass"], 0.25, False)},
                    "shadow": {
                        "background": {"enabled": False, "color": pc_color("#040302", 0.45, False), "size": 6, "xOffset": 0, "yOffset": 2},
                        "foreground": {"enabled": False, "color": pc_color("#040302", 0.45, False), "size": 4, "xOffset": 0, "yOffset": 0},
                    },
                }
            },
            "widgets": {
                "normal": {
                    "enabled": True,
                    "blurBehind": True,
                    "backgroundColor": pc_bg,
                    "foregroundColor": pc_color(fg["primary"], 1.0, False),
                    "radius": {"enabled": True, "corner": {"topLeft": 14, "topRight": 14, "bottomRight": 14, "bottomLeft": 14}},
                    "margin": {"enabled": True, "side": {"top": 0, "bottom": 0, "left": 8, "right": 8}},
                    "spacing": 6,
                    "border": {
                        "enabled": True,
                        "customSides": False,
                        "width": 1,
                        "color": pc_color(ac["brass"], 0.28, True),
                        "custom": {
                            "widths": {"left": 0, "bottom": 2, "right": 0, "top": 0},
                            "margin": {"enabled": False, "side": {"right": 0, "left": 0, "top": 0, "bottom": 0}},
                            "radius": {"enabled": False, "corner": {"topLeft": 14, "topRight": 14, "bottomRight": 14, "bottomLeft": 14}},
                        },
                    },
                    "borderSecondary": {"enabled": False, "customSides": False, "width": 0, "color": pc_color(bd["glassOuterHex"], 0.12, False)},
                    "shadow": {
                        "background": {"enabled": True, "color": pc_color("#040302", 0.48, True), "size": 7, "xOffset": 0, "yOffset": 2},
                        "foreground": {"enabled": False, "color": pc_color("#040302", 0.40, False), "size": 4, "xOffset": 0, "yOffset": 0},
                    },
                }
            },
            "trayWidgets": {
                "normal": {
                    "enabled": False,
                    "blurBehind": False,
                    "backgroundColor": pc_color(bg["surface"], 0.0, False),
                    "foregroundColor": pc_color(fg["primary"], 1.0, False),
                    "radius": {"enabled": False, "corner": {"topLeft": 8, "topRight": 8, "bottomRight": 8, "bottomLeft": 8}},
                    "margin": {"enabled": False, "side": {"top": 0, "bottom": 0, "left": 0, "right": 0}},
                    "border": {"enabled": False, "customSides": False, "width": 0, "color": pc_color(ac["brass"], 0.25, False)},
                    "borderSecondary": {"enabled": False, "customSides": False, "width": 0, "color": pc_color(ac["brass"], 0.25, False)},
                    "shadow": {
                        "background": {"enabled": False, "color": pc_color("#040302", 0.4, False), "size": 4, "xOffset": 0, "yOffset": 0},
                        "foreground": {"enabled": False, "color": pc_color("#040302", 0.4, False), "size": 4, "xOffset": 0, "yOffset": 0},
                    },
                },
                "wideTrayArrow": False,
                "customCellSizeEnabled": True,
                "customCellSize": 22,
            },
            "stockPanelSettings": {
                "position": {"enabled": False, "value": "top"},
                "alignment": {"enabled": False, "value": "center"},
                "lengthMode": {"enabled": False, "value": "fill"},
                "visibility": {"enabled": False, "value": "none"},
                "opacity": {"enabled": False, "value": "adaptive"},
                "floating": {"enabled": True, "value": True},
                "thickness": {"enabled": True, "value": 34},
                "visible": {"enabled": False, "value": True},
                "screen": {"enabled": False, "value": 0},
            },
            "configurationOverrides": {"overrides": {}, "associations": []},
            "nativePanel": {
                "background": {"enabled": True, "opacity": 0, "shadow": False},
                "floatingDialogs": True,
                "floatingDialogsAllowOverride": True,
                "fillAreaOnDeFloat": True,
                "hideWhenNoWidgetsAreVisible": False,
                "screenEdgeMargin": 0,
            },
        }
    }
    write_text(
        apps / "panel-colorizer" / "atelier-espresso-islands" / "settings.json",
        json.dumps(pc_preset, indent=2) + "\n",
    )


# ---------------------------------------------------------------------------
# 7. Bespoke 4K Procedural Wallpaper (Architectural Smoked Glass & Brass Light)
# ---------------------------------------------------------------------------

def make_wallpaper_svg(t: dict) -> str:
    """High-craft minimalist sculptural obsidian glass folds with warm antique-brass grazing rim light."""
    return """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="2160" viewBox="0 0 3840 2160">
  <defs>
    <!-- Deep warm espresso void canvas -->
    <radialGradient id="void-base" cx="72%" cy="68%" r="88%" fx="76%" fy="72%">
      <stop offset="0%" stop-color="#221B15"/>
      <stop offset="28%" stop-color="#171310"/>
      <stop offset="62%" stop-color="#110F0D"/>
      <stop offset="100%" stop-color="#090706"/>
    </radialGradient>

    <!-- Atmospheric antique brass glow lower-right -->
    <radialGradient id="brass-bloom" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#E2C38E" stop-opacity="0.24"/>
      <stop offset="28%" stop-color="#C8A46B" stop-opacity="0.14"/>
      <stop offset="60%" stop-color="#8A6C42" stop-opacity="0.05"/>
      <stop offset="100%" stop-color="#12100E" stop-opacity="0"/>
    </radialGradient>

    <!-- Whisper-faint muted sage counter-wash upper-right -->
    <radialGradient id="sage-wash" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#8FA68B" stop-opacity="0.055"/>
      <stop offset="55%" stop-color="#6A7D67" stop-opacity="0.018"/>
      <stop offset="100%" stop-color="#12100E" stop-opacity="0"/>
    </radialGradient>

    <!-- Secondary deep terracotta warmth near bottom edge -->
    <radialGradient id="ember-wash" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#9A5A3E" stop-opacity="0.08"/>
      <stop offset="65%" stop-color="#5A3324" stop-opacity="0.02"/>
      <stop offset="100%" stop-color="#12100E" stop-opacity="0"/>
    </radialGradient>

    <!-- Heavy atmospheric blur filters -->
    <filter id="blur-xl" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="165"/>
    </filter>
    <filter id="blur-md" x="-25%" y="-25%" width="150%" height="150%">
      <feGaussianBlur stdDeviation="68"/>
    </filter>
    <filter id="blur-rim" x="-15%" y="-15%" width="130%" height="130%">
      <feGaussianBlur stdDeviation="14"/>
    </filter>
    <filter id="blur-rim-tight" x="-10%" y="-10%" width="120%" height="120%">
      <feGaussianBlur stdDeviation="3.2"/>
    </filter>
    <filter id="fold-shadow" x="-18%" y="-18%" width="136%" height="136%">
      <feGaussianBlur stdDeviation="52"/>
    </filter>

    <!-- Glass plane tonal gradients -->
    <linearGradient id="plane-1" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1B1713" stop-opacity="0.62"/>
      <stop offset="48%" stop-color="#14110E" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="#0B0908" stop-opacity="0.96"/>
    </linearGradient>

    <linearGradient id="plane-2" x1="15%" y1="0%" x2="92%" y2="95%">
      <stop offset="0%" stop-color="#221C16" stop-opacity="0.58"/>
      <stop offset="42%" stop-color="#15120F" stop-opacity="0.84"/>
      <stop offset="100%" stop-color="#0A0807" stop-opacity="0.97"/>
    </linearGradient>

    <linearGradient id="plane-3" x1="0%" y1="20%" x2="100%" y2="85%">
      <stop offset="0%" stop-color="#2A221B" stop-opacity="0.52"/>
      <stop offset="35%" stop-color="#181410" stop-opacity="0.82"/>
      <stop offset="100%" stop-color="#0D0B09" stop-opacity="0.98"/>
    </linearGradient>

    <linearGradient id="plane-4" x1="10%" y1="0%" x2="88%" y2="100%">
      <stop offset="0%" stop-color="#1E1915" stop-opacity="0.72"/>
      <stop offset="50%" stop-color="#12100E" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="#080706" stop-opacity="0.99"/>
    </linearGradient>

    <!-- Rim-light gradients (antique brass grazing edge) -->
    <linearGradient id="rim-primary" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#C8A46B" stop-opacity="0"/>
      <stop offset="22%" stop-color="#C8A46B" stop-opacity="0.28"/>
      <stop offset="48%" stop-color="#F1DFBE" stop-opacity="0.92"/>
      <stop offset="68%" stop-color="#C8A46B" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="#C8A46B" stop-opacity="0"/>
    </linearGradient>

    <linearGradient id="rim-secondary" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#B9945C" stop-opacity="0"/>
      <stop offset="32%" stop-color="#C8A46B" stop-opacity="0.45"/>
      <stop offset="58%" stop-color="#E7CFA3" stop-opacity="0.62"/>
      <stop offset="85%" stop-color="#8A6E43" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#8A6E43" stop-opacity="0"/>
    </linearGradient>

    <linearGradient id="rim-whisper" x1="0%" y1="80%" x2="100%" y2="10%">
      <stop offset="0%" stop-color="#EFE8DC" stop-opacity="0"/>
      <stop offset="45%" stop-color="#D8C3A0" stop-opacity="0.22"/>
      <stop offset="72%" stop-color="#8FA68B" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#8FA68B" stop-opacity="0"/>
    </linearGradient>

    <!-- Soft internal glass specular sheen -->
    <linearGradient id="sheen-soft" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#EFE8DC" stop-opacity="0.06"/>
      <stop offset="35%" stop-color="#C8A46B" stop-opacity="0.035"/>
      <stop offset="70%" stop-color="#12100E" stop-opacity="0"/>
    </linearGradient>
    <!-- Subtle vignette -->
    <radialGradient id="vignette" cx="56%" cy="54%" r="72%">
      <stop offset="0%" stop-color="#000000" stop-opacity="0"/>
      <stop offset="72%" stop-color="#000000" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0.52"/>
    </radialGradient>
  </defs>

  <!-- Base Void -->
  <rect width="3840" height="2160" fill="url(#void-base)"/>

  <!-- Atmospheric Color Blooms -->
  <ellipse cx="2980" cy="1480" rx="1150" ry="860" fill="url(#brass-bloom)" filter="url(#blur-xl)"/>
  <ellipse cx="3320" cy="540" rx="900" ry="680" fill="url(#sage-wash)" filter="url(#blur-xl)"/>
  <ellipse cx="2420" cy="1960" rx="980" ry="520" fill="url(#ember-wash)" filter="url(#blur-xl)"/>

  <!-- Sculptural Fold 1 (Back-most tall smoked glass sweep) -->
  <path d="M 1560,2160 C 1780,1520 2260,1040 2960,540 C 3300,295 3600,120 3840,0 L 3840,2160 Z"
        fill="#050403" fill-opacity="0.52" filter="url(#fold-shadow)"/>
  <path d="M 1590,2160 C 1810,1535 2285,1055 2980,555 C 3315,315 3610,135 3840,18 L 3840,2160 Z"
        fill="url(#plane-1)"/>
  <path d="M 1590,2160 C 1810,1535 2285,1055 2980,555 C 3315,315 3610,135 3840,18"
        fill="none" stroke="url(#rim-whisper)" stroke-width="5" filter="url(#blur-rim-tight)"/>

  <!-- Sculptural Fold 2 (Deep sweeping obsidian plane) -->
  <path d="M 1890,2160 C 2090,1640 2500,1220 3120,820 C 3440,615 3690,465 3840,380 L 3840,2160 Z"
        fill="#050403" fill-opacity="0.62" filter="url(#fold-shadow)"/>
  <path d="M 1925,2160 C 2125,1655 2530,1240 3145,840 C 3460,635 3705,485 3840,402 L 3840,2160 Z"
        fill="url(#plane-2)"/>
  <path d="M 1925,2160 C 2125,1655 2530,1240 3145,840 C 3460,635 3705,485 3840,402"
        fill="none" stroke="url(#rim-secondary)" stroke-width="24" opacity="0.28" filter="url(#blur-rim)"/>
  <path d="M 1925,2160 C 2125,1655 2530,1240 3145,840 C 3460,635 3705,485 3840,402"
        fill="none" stroke="url(#rim-secondary)" stroke-width="3.2" filter="url(#blur-rim-tight)"/>

  <!-- Sculptural Fold 3 (Hero curved smoked glass with primary brass grazing edge) -->
  <path d="M 2240,2160 C 2430,1725 2765,1345 3320,1040 C 3570,900 3740,825 3840,785 L 3840,2160 Z"
        fill="#040302" fill-opacity="0.72" filter="url(#fold-shadow)"/>
  <path d="M 2278,2160 C 2468,1742 2798,1368 3348,1066 C 3592,930 3755,855 3840,818 L 3840,2160 Z"
        fill="url(#plane-3)"/>
  <!-- Translucent sheen overlay on hero plane -->
  <path d="M 2278,2160 C 2468,1742 2798,1368 3348,1066 C 3592,930 3755,855 3840,818 L 3840,1480 C 3340,1520 2780,1790 2510,2160 Z"
        fill="url(#sheen-soft)"/>
  <!-- Soft outer brass light bleed hugging the hero edge -->
  <path d="M 2278,2160 C 2468,1742 2798,1368 3348,1066 C 3592,930 3755,855 3840,818"
        fill="none" stroke="url(#rim-primary)" stroke-width="58" opacity="0.22" filter="url(#blur-md)"/>
  <path d="M 2278,2160 C 2468,1742 2798,1368 3348,1066 C 3592,930 3755,855 3840,818"
        fill="none" stroke="url(#rim-primary)" stroke-width="14" opacity="0.42" filter="url(#blur-rim)"/>
  <path d="M 2278,2160 C 2468,1742 2798,1368 3348,1066 C 3592,930 3755,855 3840,818"
        fill="none" stroke="url(#rim-primary)" stroke-width="2.6"/>

  <!-- Sculptural Fold 4 (Foreground quiet matte obsidian anchor) -->
  <path d="M 2710,2160 C 2920,1850 3260,1605 3840,1405 L 3840,2160 Z"
        fill="#040302" fill-opacity="0.78" filter="url(#fold-shadow)"/>
  <path d="M 2750,2160 C 2960,1868 3292,1630 3840,1440 L 3840,2160 Z"
        fill="url(#plane-4)"/>
  <path d="M 2750,2160 C 2960,1868 3292,1630 3840,1440"
        fill="none" stroke="url(#rim-secondary)" stroke-width="1.8" opacity="0.58"/>

  <!-- Delicate floating hairline arc (upper-right quiet architectural echo) -->
  <path d="M 1020,0 C 1220,420 1580,760 2260,1040"
        fill="none" stroke="#EFE8DC" stroke-opacity="0.032" stroke-width="1.4"/>
  <path d="M 1080,0 C 1280,415 1640,745 2340,1010"
        fill="none" stroke="#C8A46B" stroke-opacity="0.045" stroke-width="1.1"/>

  <!-- Soft corner vignette -->
  <rect width="3840" height="2160" fill="url(#vignette)"/>
</svg>
"""


def build_wallpaper(t: dict) -> None:
    wp_dir = DIST / "wallpapers" / t["meta"]["id"]
    img_dir = wp_dir / "contents" / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(parents=True, exist_ok=True)

    svg_path = BUILD / "wallpaper.svg"
    write_text(svg_path, make_wallpaper_svg(t))

    raw_4k = BUILD / "wallpaper-raw-4k.png"
    out_4k = img_dir / "3840x2160.png"
    out_1080 = img_dir / "1920x1080.png"

    subprocess.run(
        ["rsvg-convert", "-w", "3840", "-h", "2160", "-o", str(raw_4k), str(svg_path)],
        check=True,
    )
    # Apply subtle monochromatic analog editorial film grain to eliminate 8-bit banding
    subprocess.run(
        [
            "magick",
            str(raw_4k),
            "-colorspace", "sRGB",
            "-attenuate", "0.09",
            "+noise", "Gaussian",
            "-channel", "RGB",
            "-evaluate", "Multiply", "1.0",
            "+channel",
            "-depth", "8",
            f"PNG24:{out_4k}",
        ],
        check=True,
    )
    # Generate crisp 1080p variant via Lanczos
    subprocess.run(
        ["magick", str(out_4k), "-filter", "Lanczos", "-resize", "1920x1080!", f"PNG24:{out_1080}"],
        check=True,
    )

    meta = {
        "KPackageStructure": "Plasma/Wallpaper",
        "KPlugin": {
            "Authors": [{"Name": t["meta"]["author"]}],
            "Id": t["meta"]["id"],
            "License": t["meta"]["license"],
            "Name": t["meta"]["name"],
            "Version": t["meta"]["version"],
            "Description": "Architectural Smoked Glass and Antique Brass Light wallpaper",
        },
    }
    write_text(wp_dir / "metadata.json", json.dumps(meta, indent=4) + "\n")


# ---------------------------------------------------------------------------
# 8. Preview Sheet & Look-and-Feel Thumbnails
# ---------------------------------------------------------------------------

def build_preview_sheet(t: dict) -> Path:
    """Render a crisp visual craft inspection sheet combining wallpaper, tokens, window dots, panel, and icons."""
    c = t["colors"]
    bg, bd, fg, ac, sm = c["bg"], c["border"], c["fg"], c["accent"], c["semantic"]
    dots = c["dots"]

    # Inline a mini mockup overlay SVG composited directly onto the 1920x1080 wallpaper
    wp_1080 = DIST / "wallpapers" / t["meta"]["id"] / "contents" / "images" / "1920x1080.png"
    icon_dir = DIST / "icons" / t["meta"]["iconTheme"] / "scalable" / "places"

    # Build swatches
    swatches = [
        ("Void", bg["void"]),
        ("Canvas", bg["canvas"]),
        ("Surface", bg["surface"]),
        ("Hover", bg["surfaceHover"]),
        ("Brass", ac["brass"]),
        ("Sage", sm["sage"]),
        ("Terracotta", sm["terracotta"]),
        ("Ochre", sm["ochre"]),
        ("Ivory", fg["primary"]),
        ("Stone", fg["secondary"]),
    ]
    swatch_svg = []
    for i, (label, hx) in enumerate(swatches):
        x = 76 + i * 144
        swatch_svg.append(
            f'<rect x="{x}" y="818" width="128" height="62" rx="10" fill="{hx}" stroke="#FFF4E2" stroke-opacity="0.14" stroke-width="1"/>'
            f'<text x="{x + 12}" y="902" fill="{fg["primary"]}" font-family="Plus Jakarta Sans, sans-serif" font-size="14" font-weight="600">{label}</text>'
            f'<text x="{x + 12}" y="922" fill="{fg["secondary"]}" font-family="JetBrainsMono Nerd Font, monospace" font-size="12">{hx.upper()}</text>'
        )

    overlay_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1000" viewBox="0 0 1600 1000">
  <!-- Header Eyebrow & Title -->
  <rect x="76" y="42" width="196" height="28" rx="14" fill="#191613" fill-opacity="0.90" stroke="#C8A46B" stroke-opacity="0.32" stroke-width="1"/>
  <text x="92" y="61" fill="{ac['brass']}" font-family="Plus Jakarta Sans, sans-serif" font-size="11" font-weight="600" letter-spacing="2">KDE PLASMA 6.6 SUITE</text>
  <text x="76" y="128" fill="{fg['primary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="48" font-weight="700">Atelier Espresso</text>
  <text x="76" y="162" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="18">Editorial Dark Espresso  ·  Antique Brass &amp; Muted Sage  ·  Smoked Glass Chrome</text>

  <!-- Floating Smoked Glass Top Panel -->
  <g transform="translate(76, 198)">
    <rect width="1448" height="44" rx="14" fill="{bg['glassPanel']}" fill-opacity="0.88" stroke="#F4ECE0" stroke-opacity="0.11" stroke-width="1"/>
    <line x1="16" y1="1.2" x2="1432" y2="1.2" stroke="#FFF4E2" stroke-opacity="0.13" stroke-width="1"/>
    <circle cx="28" cy="22" r="7" fill="{ac['brass']}"/>
    <text x="48" y="27" fill="{fg['primary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13" font-weight="600">Dolphin</text>
    <text x="118" y="27" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13">File   Edit   View   Go   Tools</text>
    <rect x="652" y="13" width="12" height="18" rx="4" fill="{ac['brass']}" fill-opacity="0.9"/>
    <rect x="672" y="13" width="12" height="18" rx="4" fill="#EFE8DC" fill-opacity="0.18"/>
    <text x="1296" y="27" fill="{sm['sage']}" font-family="JetBrainsMono Nerd Font, monospace" font-size="12">92%</text>
    <text x="1340" y="27" fill="{fg['primary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13" font-weight="600">Tue 20:15</text>
  </g>

  <!-- Mock Window (Double-Bezel + Sculpted Editorial Dots) -->
  <g transform="translate(76, 274)">
    <!-- Outer soft shadow -->
    <rect x="0" y="12" width="900" height="486" rx="16" fill="#000000" fill-opacity="0.48"/>
    <!-- Window Body -->
    <rect width="900" height="486" rx="12" fill="{bg['canvas']}" stroke="#F4ECE0" stroke-opacity="0.11" stroke-width="1"/>
    <!-- Top Inner Specular Sheen -->
    <line x1="14" y1="1.2" x2="886" y2="1.2" stroke="#FFF4E2" stroke-opacity="0.14" stroke-width="1"/>
    <!-- Titlebar divider -->
    <line x1="1" y1="42" x2="899" y2="42" stroke="#F4ECE0" stroke-opacity="0.06" stroke-width="1"/>
    <!-- Sculpted Editorial Dots (active hovered showcase) -->
    <circle cx="28" cy="21" r="6.5" fill="{sm['terracotta']}"/>
    <path d="M 25.3,18.3 L 30.7,23.7 M 30.7,18.3 L 25.3,23.7" stroke="{dots['glyph']}" stroke-width="1.4" stroke-linecap="round"/>
    <circle cx="52" cy="21" r="6.5" fill="{ac['brass']}"/>
    <path d="M 49.4,21 L 54.6,21 M 52,18.4 L 52,23.6" stroke="{dots['glyph']}" stroke-width="1.4" stroke-linecap="round"/>
    <circle cx="76" cy="21" r="6.5" fill="{sm['sage']}"/>
    <path d="M 49.4,21 L 54.6,21" transform="translate(24,0)" stroke="{dots['glyph']}" stroke-width="1.4" stroke-linecap="round"/>
    <text x="450" y="26" text-anchor="middle" fill="{fg['primary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13" font-weight="600">Atelier Espresso  —  Konsole &amp; Surfaces</text>

    <!-- Sidebar -->
    <rect x="1" y="43" width="218" height="442" fill="{bg['canvasAlt']}"/>
    <line x1="219" y1="43" x2="219" y2="485" stroke="#F4ECE0" stroke-opacity="0.06" stroke-width="1"/>
    <rect x="14" y="64" width="192" height="34" rx="8" fill="{ac['brass']}" fill-opacity="0.16" stroke="{ac['brass']}" stroke-opacity="0.34" stroke-width="1"/>
    <text x="28" y="86" fill="{ac['brass']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13" font-weight="600">Workspace</text>
    <text x="28" y="124" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13">Color Tokens</text>
    <text x="28" y="158" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13">Aurorae Chrome</text>
    <text x="28" y="192" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13">Kvantum Qt6</text>
    <text x="28" y="226" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13">Icons &amp; Fonts</text>

    <!-- Inner Terminal Card -->
    <rect x="242" y="66" width="634" height="270" rx="10" fill="{bg['void']}" stroke="#F4ECE0" stroke-opacity="0.08" stroke-width="1"/>
    <text x="266" y="102" fill="{sm['sage']}" font-family="JetBrainsMono Nerd Font, monospace" font-size="14">user@plasma</text>
    <text x="358" y="102" fill="{fg['secondary']}" font-family="JetBrainsMono Nerd Font, monospace" font-size="14"> ~/atelier-espresso-kde</text>
    <text x="266" y="128" fill="{ac['brass']}" font-family="JetBrainsMono Nerd Font, monospace" font-size="14">$ ./install.sh --apply</text>
    <text x="266" y="162" fill="{fg['secondary']}" font-family="JetBrainsMono Nerd Font, monospace" font-size="13">✓ Backup saved   ~/.local/share/atelier-espresso-backups/</text>
    <text x="266" y="188" fill="{sm['sage']}" font-family="JetBrainsMono Nerd Font, monospace" font-size="13">✓ ColorScheme    AtelierEspresso</text>
    <text x="266" y="214" fill="{sm['sage']}" font-family="JetBrainsMono Nerd Font, monospace" font-size="13">✓ Decoration     org.kde.kwin.aurorae.v2</text>
    <text x="266" y="240" fill="{sm['sage']}" font-family="JetBrainsMono Nerd Font, monospace" font-size="13">✓ Kvantum Qt6    solid matte + frosted menus</text>
    <text x="266" y="266" fill="{sm['ochre']}" font-family="JetBrainsMono Nerd Font, monospace" font-size="13">✓ Preserved      kzones · ButtonsOnLeft=XAI · ButtonsOnRight=SMH</text>
    <text x="266" y="302" fill="{ac['brass']}" font-family="JetBrainsMono Nerd Font, monospace" font-size="13">█ Ready — copy bundle to Home machine</text>

    <!-- Buttons showcase -->
    <rect x="242" y="362" width="166" height="40" rx="10" fill="{ac['brass']}"/>
    <text x="325" y="387" text-anchor="middle" fill="{fg['onAccent']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13" font-weight="700">Apply Theme</text>
    <rect x="422" y="362" width="166" height="40" rx="10" fill="{bg['surface']}" stroke="#F4ECE0" stroke-opacity="0.14" stroke-width="1"/>
    <text x="505" y="387" text-anchor="middle" fill="{fg['primary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13" font-weight="600">Preview Bundle</text>
    <rect x="602" y="362" width="166" height="40" rx="10" fill="{bg['surface']}" stroke="{sm['terracotta']}" stroke-opacity="0.45" stroke-width="1"/>
    <text x="685" y="387" text-anchor="middle" fill="{sm['terracotta']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13" font-weight="600">Rollback</text>

    <!-- Progress track -->
    <rect x="242" y="426" width="634" height="5" rx="2.5" fill="{bg['surfaceActive']}"/>
    <rect x="242" y="426" width="446" height="5" rx="2.5" fill="{ac['brass']}"/>
  </g>

  <!-- Right Card: Dot States & Smoked Glass Tooltip -->
  <g transform="translate(1012, 274)">
    <rect width="512" height="226" rx="14" fill="{bg['glassMenu']}" fill-opacity="0.90" stroke="#F4ECE0" stroke-opacity="0.10" stroke-width="1"/>
    <line x1="16" y1="1.2" x2="496" y2="1.2" stroke="#FFF4E2" stroke-opacity="0.12" stroke-width="1"/>
    <text x="28" y="38" fill="{fg['primary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="15" font-weight="600">Sculpted Editorial Dots</text>
    <!-- Rest -->
    <text x="28" y="78" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13">Rest (active)</text>
    <circle cx="190" cy="73" r="8" fill="{dots['rest']}" stroke="#FFF4E2" stroke-opacity="0.14" stroke-width="1"/>
    <circle cx="224" cy="73" r="8" fill="{dots['rest']}" stroke="#FFF4E2" stroke-opacity="0.14" stroke-width="1"/>
    <circle cx="258" cy="73" r="8" fill="{dots['rest']}" stroke="#FFF4E2" stroke-opacity="0.14" stroke-width="1"/>
    <!-- Hover -->
    <text x="28" y="128" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13">Hover (semantic)</text>
    <circle cx="190" cy="123" r="8" fill="{sm['terracotta']}"/>
    <path d="M 186.6,119.6 L 193.4,126.4 M 193.4,119.6 L 186.6,126.4" stroke="{dots['glyph']}" stroke-width="1.6" stroke-linecap="round"/>
    <circle cx="224" cy="123" r="8" fill="{ac['brass']}"/>
    <path d="M 220.6,123 L 227.4,123 M 224,119.6 L 224,126.4" stroke="{dots['glyph']}" stroke-width="1.6" stroke-linecap="round"/>
    <circle cx="258" cy="123" r="8" fill="{sm['sage']}"/>
    <path d="M 254.6,123 L 261.4,123" stroke="{dots['glyph']}" stroke-width="1.6" stroke-linecap="round"/>
    <!-- Inactive -->
    <text x="28" y="178" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13">Inactive window</text>
    <circle cx="190" cy="173" r="8" fill="{dots['inactive']}" stroke="#FFF4E2" stroke-opacity="0.06" stroke-width="1"/>
    <circle cx="224" cy="173" r="8" fill="{dots['inactive']}" stroke="#FFF4E2" stroke-opacity="0.06" stroke-width="1"/>
    <circle cx="258" cy="173" r="8" fill="{dots['inactive']}" stroke="#FFF4E2" stroke-opacity="0.06" stroke-width="1"/>
  </g>

  <!-- Right Card Bottom: Brass Folder Overlay showcase background -->
  <g transform="translate(1012, 526)">
    <rect width="512" height="234" rx="14" fill="{bg['glassMenu']}" fill-opacity="0.90" stroke="#F4ECE0" stroke-opacity="0.10" stroke-width="1"/>
    <line x1="16" y1="1.2" x2="496" y2="1.2" stroke="#FFF4E2" stroke-opacity="0.12" stroke-width="1"/>
    <text x="28" y="38" fill="{fg['primary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="15" font-weight="600">Antique Brass Folder Overlay</text>
    <text x="28" y="60" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="12">Inherits Papirus-Dark · breeze-dark · hicolor</text>
    <text x="72" y="198" text-anchor="middle" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="12">folder</text>
    <text x="164" y="198" text-anchor="middle" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="12">home</text>
    <text x="256" y="198" text-anchor="middle" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="12">code</text>
    <text x="348" y="198" text-anchor="middle" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="12">git</text>
    <text x="440" y="198" text-anchor="middle" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="12">downloads</text>
  </g>

  <!-- Palette Swatches -->
  <text x="76" y="800" fill="{fg['secondary']}" font-family="Plus Jakarta Sans, sans-serif" font-size="13" font-weight="600" letter-spacing="1.5">PALETTE TOKENS</text>
  {''.join(swatch_svg)}
</svg>
"""
    ov_svg_path = BUILD / "preview-overlay.svg"
    ov_png_path = BUILD / "preview-overlay.png"
    sheet_path = BUILD / "preview-sheet.png"
    write_text(ov_svg_path, overlay_svg)

    # Render overlay with bundled fonts visible via fontconfig
    subprocess.run(["rsvg-convert", "-w", "1600", "-h", "1000", "-o", str(ov_png_path), str(ov_svg_path)], check=True)

    # Render 5 folder icons to PNG and composite cleanly onto sheet
    icon_names = ["folder", "folder-home", "folder-code", "folder-git", "folder-download"]
    icon_pngs = []
    for iname in icon_names:
        ipng = BUILD / f"icon-{iname}.png"
        subprocess.run(["rsvg-convert", "-w", "76", "-h", "76", "-o", str(ipng), str(icon_dir / f"{iname}.svg")], check=True)
        icon_pngs.append(ipng)

    cmd = [
        "magick",
        str(wp_1080),
        "-resize", "1600x1000^",
        "-gravity", "center",
        "-extent", "1600x1000",
        "-modulate", "92,95,100",
        str(ov_png_path),
        "-gravity", "NorthWest",
        "-composite",
    ]
    for i, ipng in enumerate(icon_pngs):
        ix = 1012 + 34 + i * 92
        iy = 526 + 98
        cmd.extend([str(ipng), "-geometry", f"+{ix}+{iy}", "-composite"])
    cmd.append(f"PNG24:{sheet_path}")
    subprocess.run(cmd, check=True)

    # Also emit Look-and-Feel thumbnails
    prev_dir = DIST / "look-and-feel" / t["meta"]["id"] / "contents" / "previews"
    prev_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["magick", str(sheet_path), "-filter", "Lanczos", "-resize", "1280x800!", f"PNG24:{prev_dir / 'fullscreenpreview.png'}"], check=True)
    subprocess.run(["magick", str(sheet_path), "-filter", "Lanczos", "-resize", "800x500!", f"PNG24:{prev_dir / 'preview.png'}"], check=True)
    return sheet_path


# ---------------------------------------------------------------------------
# Build Orchestrator
# ---------------------------------------------------------------------------

def build_all(t: dict) -> None:
    tid = t["meta"]["id"]
    name = t["meta"]["name"]

    # 1. Color scheme
    colors_text = make_color_scheme(t)
    write_text(DIST / "color-schemes" / f"{tid}.colors", colors_text)

    # 2. Plasma 6 Desktop Style
    dt = DIST / "plasma" / "desktoptheme" / tid
    dt_meta = {
        "KPlugin": {
            "Authors": [{"Name": t["meta"]["author"]}],
            "Category": "",
            "Description": t["meta"]["description"],
            "EnabledByDefault": True,
            "Id": tid,
            "License": t["meta"]["license"],
            "Name": name,
            "Version": t["meta"]["version"],
        },
        "X-Plasma-API": "5.0",
    }
    write_text(dt / "metadata.json", json.dumps(dt_meta, indent=4) + "\n")
    write_text(dt / "colors", colors_text)
    write_text(
        dt / "plasmarc",
        """[Wallpaper]
defaultWallpaperTheme=AtelierEspresso
defaultFileSuffix=.png
defaultWidth=3840
defaultHeight=2160

[ContrastEffect]
enabled=true
contrast=1.05
saturation=1.25

[AdaptiveTransparency]
enabled=true
""",
    )
    bg = t["colors"]["bg"]
    glass_panel_svg = make_glass_panel_svg(t, bg["glassPanel"], bg["glassOpacityPanel"], radius=14, include_thick=True, margin=6, shadow_size=12, border_opacity=0.10, highlight_opacity=0.12)
    solid_panel_svg = make_glass_panel_svg(t, bg["canvas"], 1.0, radius=14, include_thick=True, margin=6, shadow_size=12, border_opacity=0.12, highlight_opacity=0.12)
    glass_dialog_svg = make_glass_panel_svg(t, bg["glassMenu"], bg["glassOpacityMenu"], radius=14, include_thick=False, margin=8, shadow_size=14, border_opacity=0.11, highlight_opacity=0.12)
    solid_dialog_svg = make_glass_panel_svg(t, bg["canvas"], 1.0, radius=14, include_thick=False, margin=8, shadow_size=14, border_opacity=0.12, highlight_opacity=0.12)
    tooltip_svg = make_glass_panel_svg(t, bg["glassMenu"], 0.94, radius=10, include_thick=False, margin=6, shadow_size=10, border_opacity=0.11, highlight_opacity=0.10)

    write_svgz(dt / "widgets" / "panel-background.svgz", glass_panel_svg)
    write_svgz(dt / "opaque" / "widgets" / "panel-background.svgz", solid_panel_svg)
    write_svgz(dt / "solid" / "widgets" / "panel-background.svgz", solid_panel_svg)
    write_svgz(dt / "dialogs" / "background.svgz", glass_dialog_svg)
    write_svgz(dt / "opaque" / "dialogs" / "background.svgz", solid_dialog_svg)
    write_svgz(dt / "solid" / "dialogs" / "background.svgz", solid_dialog_svg)
    write_svgz(dt / "widgets" / "tooltip.svgz", tooltip_svg)
    write_svgz(dt / "widgets" / "tasks.svgz", make_tasks_svg(t))
    write_svgz(dt / "widgets" / "viewitem.svgz", make_viewitem_svg(t))
    write_svgz(dt / "widgets" / "button.svgz", make_button_svg(t))
    write_svgz(dt / "widgets" / "plasmoidheading.svgz", make_plasmoidheading_svg(t))

    # 3. Kvantum Qt6 theme
    kv = DIST / "kvantum" / tid
    write_text(kv / f"{tid}.kvconfig", make_kvantum_config(t))
    write_text(kv / f"{tid}.svg", make_kvantum_svg(t))

    # 4. Aurorae v2 window decoration
    au = DIST / "aurorae" / tid
    au_meta = {
        "KPackageStructure": "aurorae",
        "KPlugin": {
            "Authors": [{"Name": t["meta"]["author"]}],
            "Category": "Plasma 6 Window Decorations",
            "ServiceTypes": ["aurorae"],
            "EnabledByDefault": True,
            "Name": name,
            "Description": f"{name} window decorations with Sculpted Editorial Dots",
            "Id": tid,
            "License": t["meta"]["license"],
            "Version": t["meta"]["version"],
            "X-KDE-PluginInfo-blur": False,
        },
    }
    write_text(au / "metadata.json", json.dumps(au_meta, indent=4) + "\n")
    write_text(
        au / "metadata.desktop",
        f"""[Desktop Entry]
Name={name}
Comment={name} window decorations with Sculpted Editorial Dots
X-KDE-PluginInfo-Author={t['meta']['author']}
X-KDE-PluginInfo-Name={tid}
X-KDE-PluginInfo-Version={t['meta']['version']}
X-KDE-PluginInfo-Category=Window Decorations
X-KDE-PluginInfo-License={t['meta']['license']}
X-KDE-PluginInfo-EnabledByDefault=true
""",
    )
    write_text(au / f"{tid}rc", make_aurorae_rc(t))
    write_text(au / "decoration.svg", make_aurorae_decoration_svg(t))
    for btn in ("close", "maximize", "restore", "minimize", "alldesktops", "keepabove", "keepbelow", "help", "shade"):
        write_text(au / f"{btn}.svg", make_aurorae_button_svg(t, btn))

    # 5. Custom Brass-Tinted Icon Overlay
    build_icons(t)

    # 6. Konsole, GTK3/4 & Companion App/Shell Themes
    write_text(DIST / "konsole" / f"{tid}.colorscheme", make_konsole_scheme(t))
    write_text(DIST / "gtk" / "atelier-espresso.css", make_gtk_css(t))
    build_app_themes(t)
    from hyprland_gen import build_hyprland
    build_hyprland(t, DIST)

    # 7. Global Look-and-Feel
    lf = DIST / "look-and-feel" / tid
    lf_meta = {
        "KPackageStructure": "Plasma/LookAndFeel",
        "KPlugin": {
            "Authors": [{"Name": t["meta"]["author"]}],
            "Category": "Global Themes (Plasma 6)",
            "ServiceTypes": ["Plasma/LookAndFeel"],
            "EnabledByDefault": True,
            "Name": name,
            "Description": t["meta"]["description"],
            "Id": tid,
            "Version": t["meta"]["version"],
            "License": t["meta"]["license"],
            "Keywords": "Desktop;Workspace;Appearance;Look and Feel;Dark;Editorial;Espresso;",
            "X-Plasma-APIVersion": "2",
        },
    }
    write_text(lf / "metadata.json", json.dumps(lf_meta, indent=4) + "\n")
    write_text(
        lf / "contents" / "defaults",
        f"""[kcminputrc][Mouse]
cursorTheme={t['meta']['cursorTheme']}

[kdeglobals][General]
ColorScheme={tid}

[kdeglobals][KDE]
widgetStyle=kvantum-dark

[kdeglobals][Icons]
Theme={t['meta']['iconTheme']}

[kwinrc][org.kde.kdecoration2]
library=org.kde.kwin.aurorae.v2
theme=__aurorae__svg__{tid}
BorderSize=Normal
BorderSizeAuto=false

[plasmarc][Theme]
name={tid}
""",
    )

    # 8. Wallpaper & Preview Sheet
    build_wallpaper(t)
    sheet = build_preview_sheet(t)
    print(f"[build] Generated complete {name} suite in {DIST}")
    print(f"[build] Preview sheet: {sheet}")


def verify_all(t: dict) -> None:
    tid = t["meta"]["id"]
    errors: list[str] = []

    def check_xml_and_ids(path: Path, required_ids: list[str] | None = None, render_check: bool = True) -> None:
        if path.suffix == ".svgz":
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                data = fh.read()
        else:
            data = path.read_text(encoding="utf-8")
        try:
            root = ET.fromstring(data)
        except ET.ParseError as exc:
            errors.append(f"XML parse failed: {path}: {exc}")
            return
        ids = {el.attrib.get("id") for el in root.iter() if "id" in el.attrib}
        if required_ids:
            missing = [rid for rid in required_ids if rid not in ids]
            if missing:
                errors.append(f"Missing IDs in {path}: {missing}")
        if render_check:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=True) as tmp_png:
                if path.suffix == ".svgz":
                    with tempfile.NamedTemporaryFile(suffix=".svg", delete=True) as tmp_svg:
                        tmp_svg.write(data.encode("utf-8"))
                        tmp_svg.flush()
                        res = subprocess.run(["rsvg-convert", "-o", tmp_png.name, tmp_svg.name], capture_output=True)
                else:
                    res = subprocess.run(["rsvg-convert", "-o", tmp_png.name, str(path)], capture_output=True)
                if res.returncode != 0 or Path(tmp_png.name).stat().st_size == 0:
                    errors.append(f"rsvg-convert failed for {path}: {res.stderr.decode(errors='ignore')}")

    # Check Kvantum ID preservation against source
    src_kv_ids = {el.attrib["id"] for el in ET.fromstring((KV_SOURCE_DIR / "KvGnomeDark.svg").read_text()) if "id" in el.attrib}
    src_kv_all_ids = {el.attrib["id"] for el in ET.fromstring((KV_SOURCE_DIR / "KvGnomeDark.svg").read_text()).iter() if "id" in el.attrib}
    check_xml_and_ids(DIST / "kvantum" / tid / f"{tid}.svg", sorted(src_kv_ids), render_check=True)
    dst_kv_all_ids = {el.attrib["id"] for el in ET.fromstring((DIST / "kvantum" / tid / f"{tid}.svg").read_text()).iter() if "id" in el.attrib}
    if not src_kv_all_ids.issubset(dst_kv_all_ids):
        errors.append(f"Kvantum SVG lost IDs: {sorted(src_kv_all_ids - dst_kv_all_ids)[:10]}")

    panel_ids = [
        "center", "top", "bottom", "left", "right", "topleft", "topright", "bottomleft", "bottomright",
        "mask-center", "mask-top", "mask-bottom", "mask-left", "mask-right", "mask-topleft", "mask-topright", "mask-bottomleft", "mask-bottomright",
        "shadow-top", "shadow-bottom", "shadow-left", "shadow-right", "shadow-topleft", "shadow-topright", "shadow-bottomleft", "shadow-bottomright",
        "hint-top-margin", "hint-bottom-margin", "hint-left-margin", "hint-right-margin",
    ]
    dt = DIST / "plasma" / "desktoptheme" / tid
    for rel in ("widgets/panel-background.svgz", "opaque/widgets/panel-background.svgz", "solid/widgets/panel-background.svgz"):
        check_xml_and_ids(dt / rel, panel_ids + ["thick-center", "thick-hint-top-margin"])
    for rel in ("dialogs/background.svgz", "opaque/dialogs/background.svgz", "solid/dialogs/background.svgz", "widgets/tooltip.svgz"):
        check_xml_and_ids(dt / rel, panel_ids)
    for rel in ("widgets/tasks.svgz", "widgets/viewitem.svgz", "widgets/button.svgz", "widgets/plasmoidheading.svgz"):
        check_xml_and_ids(dt / rel)

    au = DIST / "aurorae" / tid
    dec_ids = [
        f"{p}-{s}"
        for p in ("decoration", "decoration-inactive", "mask")
        for s in ("center", "top", "bottom", "left", "right", "topleft", "topright", "bottomleft", "bottomright")
    ]
    check_xml_and_ids(au / "decoration.svg", dec_ids)
    btn_ids = ["active-center", "hover-center", "pressed-center", "inactive-center", "deactivated-center"]
    for btn in ("close", "maximize", "restore", "minimize", "alldesktops", "keepabove", "keepbelow", "help", "shade"):
        check_xml_and_ids(au / f"{btn}.svg", btn_ids)

    icon_svgs = sorted((DIST / "icons" / t["meta"]["iconTheme"] / "scalable" / "places").glob("*.svg"))
    mime_svgs = sorted((DIST / "icons" / t["meta"]["iconTheme"] / "scalable" / "mimetypes").glob("*.svg"))
    status_svgs = sorted((DIST / "icons" / t["meta"]["iconTheme"] / "scalable" / "status").glob("*.svg"))
    if len(icon_svgs) < 35:
        errors.append(f"Expected >= 35 place icon SVGs, got {len(icon_svgs)}")
    if len(mime_svgs) < 20:
        errors.append(f"Expected >= 20 mimetype icon SVGs, got {len(mime_svgs)}")
    if len(status_svgs) < 40:
        errors.append(f"Expected >= 40 status icon SVGs, got {len(status_svgs)}")
    for isvg in icon_svgs + mime_svgs + status_svgs:
        check_xml_and_ids(isvg)
    for rel in ("icons/audio.svgz", "icons/klipper.svgz", "icons/notification.svgz", "icons/kdeconnect.svgz"):
        check_xml_and_ids(dt / rel)

    # Validate companion app JSON files
    for jp in (
        DIST / "apps" / "vscode" / "atelier-espresso-theme" / "package.json",
        DIST / "apps" / "vscode" / "atelier-espresso-theme" / "themes" / "atelier-espresso-color-theme.json",
        DIST / "apps" / "zed" / "atelier-espresso.json",
        DIST / "apps" / "panel-colorizer" / "atelier-espresso-islands" / "settings.json",
        DIST / "hyprland" / "waybar" / "config.jsonc",
        DIST / "hyprland" / "swaync" / "config.json",
        DIST / "hyprland" / "fastfetch" / "config.jsonc",
    ):
        try:
            json.loads(jp.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON {jp}: {exc}")

    # Verify Waybar tz-clock.py syntax
    tz_py = DIST / "hyprland" / "waybar" / "tz-clock.py"
    if not tz_py.exists():
        errors.append(f"Missing {tz_py}")
    else:
        res = subprocess.run([sys.executable, "-m", "py_compile", str(tz_py)], capture_output=True)
        if res.returncode != 0:
            errors.append(f"py_compile failed for {tz_py}: {res.stderr.decode(errors='ignore')}")

    # Check wallpaper files exist and are valid sizes
    for res in ("3840x2160.png", "1920x1080.png"):
        p = DIST / "wallpapers" / tid / "contents" / "images" / res
        if not p.exists() or p.stat().st_size < 50_000:
            errors.append(f"Wallpaper missing or too small: {p}")

    if errors:
        for e in errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        sys.exit(1)

    total_svgs = len(list(DIST.rglob("*.svg"))) + len(list(DIST.rglob("*.svgz")))
    print(f"[verify] PASS — {total_svgs} SVG/SVGz files parsed, ID-checked, and rendered cleanly via rsvg-convert.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true", help="Validate all SVGs, required IDs, and renders")
    args = parser.parse_args()
    tokens = load_tokens()
    build_all(tokens)
    if args.verify:
        verify_all(tokens)


if __name__ == "__main__":
    main()
