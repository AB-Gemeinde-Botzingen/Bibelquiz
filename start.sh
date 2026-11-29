#!/usr/bin/env bash
# Startet aus jedem Arbeitsverzeichnis; installiert zur Laufzeit nichts.
set -euo pipefail
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"
PYTHON="$PROJECT_DIR/.venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then
  echo 'Die Python-Umgebung fehlt. Einmalig im Projektordner ausführen:' >&2
  echo '  python3 -m venv .venv' >&2
  echo '  .venv/bin/python -m pip install -r requirements.txt' >&2
  exit 1
fi
if ! "$PYTHON" -c 'import flask, PIL' >/dev/null 2>&1; then
  echo 'Abhängigkeiten fehlen. Einmalig ausführen: .venv/bin/python -m pip install -r requirements.txt' >&2
  exit 1
fi
exec "$PYTHON" "$PROJECT_DIR/app.py" "$@"
