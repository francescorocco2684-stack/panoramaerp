@echo off
rem Avvio per Windows (nome e titolo della finestra li mette run.py, da config.py): crea l'ambiente la prima volta, poi parte.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3 -m venv .venv 2>nul || python -m venv .venv
)
if not exist .venv\Scripts\python.exe (
  echo Python non trovato: installalo da python.org e spunta "Add python.exe to PATH".
  pause
  exit /b 1
)
.venv\Scripts\python.exe -c "import fastapi, uvicorn, websockets, segno, cryptography" 2>nul || .venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run.py %*
pause
