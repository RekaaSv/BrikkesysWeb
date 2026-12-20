@echo off
rem Starter Brikkesys lopskontor pa port 5000 (Windows). Lukk vinduet for a stoppe serveren.
cd /d "%~dp0"
if not exist .secret powershell -NoProfile -Command "([guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')) | Set-Content -NoNewline -Encoding ascii .secret"
set /p BRIKKESYS_SECRET=<.secret
if not exist ".venv\Scripts\waitress-serve.exe" (
  echo Kjor install.bat forst.
  pause
  exit /b 1
)
echo Brikkesys lopskontor kjorer pa port 5000. Lukk dette vinduet for a stoppe.
".venv\Scripts\waitress-serve.exe" --listen=0.0.0.0:5000 app:app
pause
