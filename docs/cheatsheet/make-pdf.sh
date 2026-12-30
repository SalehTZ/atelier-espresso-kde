#!/usr/bin/env bash
# Regenerate the printable A5 cheatsheet PDFs from the HTML sources.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

for bin in google-chrome-stable google-chrome chromium chromium-browser; do
  if command -v "$bin" >/dev/null 2>&1; then
    CHROME="$bin"
    break
  fi
done

if [ -z "${CHROME:-}" ]; then
  echo "[error] No Chromium-based browser found (google-chrome or chromium)." >&2
  exit 1
fi

for stem in atelier-espresso-shortcuts-a5 atelier-espresso-shortcuts-a5-bw; do
  HTML="$DIR/$stem.html"
  PDF="$DIR/$stem.pdf"
  "$CHROME" --headless=new --disable-gpu --no-sandbox --no-pdf-header-footer \
    --print-to-pdf="$PDF" "file://$HTML" >/dev/null 2>&1
  echo "[ok] $PDF"
done
