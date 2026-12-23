#!/bin/sh
# Avvio per Linux/macOS (il nome del gioco lo mostra run.py, da config.py): crea l'ambiente la prima volta, poi parte.
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv || exit 1
fi
.venv/bin/python -c "import fastapi, uvicorn, websockets, segno, cryptography" 2>/dev/null \
  || .venv/bin/python -m pip install -r requirements.txt || exit 1
exec .venv/bin/python run.py "$@"
