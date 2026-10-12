#!/usr/bin/env bash
set -euo pipefail
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
URL='http://127.0.0.1:5000/'
if command -v chromium >/dev/null 2>&1; then
  BROWSER="$(command -v chromium)"
elif command -v chromium-browser >/dev/null 2>&1; then
  BROWSER="$(command -v chromium-browser)"
else
  echo 'Chromium fehlt. Bitte Chromium installieren.' >&2
  exit 1
fi
# Wartet auf Flask, auch wenn der Server nach dem Desktop startet.
while ! curl --silent --fail --max-time 2 "${URL}api/health" >/dev/null; do
  sleep 2
done
# Eigene Profildateien, damit vorhandene Browserfenster den Kiosk nicht übernehmen.
KIOSK_PROFILE="${XDG_CONFIG_HOME:-$HOME/.config}/bibelquiz-chromium"
mkdir -p "$KIOSK_PROFILE"
# Chromium nach versehentlichem Schließen erneut öffnen.
while true; do
  "$BROWSER" --kiosk --no-first-run --no-default-browser-check \
    --disable-session-crashed-bubble --disable-pinch --overscroll-history-navigation=0 \
    --user-data-dir="$KIOSK_PROFILE" "$URL" || true
  sleep 2
done
