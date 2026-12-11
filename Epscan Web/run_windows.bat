@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [EPSCAN] Membuat virtual environment...
  py -m venv .venv 2>nul || python -m venv .venv
)

".venv\Scripts\python.exe" -c "import flask, werkzeug, numpy, PIL, scipy" >nul 2>&1
if errorlevel 1 (
  echo [EPSCAN] Memasang dependency prototype...
  ".venv\Scripts\python.exe" -m pip install -r requirements-lite.txt
  if errorlevel 1 goto :error
) else (
  echo [EPSCAN] Dependency sudah tersedia.
)

echo.
echo [EPSCAN] Menjalankan http://127.0.0.1:5000
start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 2; Start-Process 'http://127.0.0.1:5000'"
".venv\Scripts\python.exe" app.py
goto :end

:error
echo.
echo [EPSCAN] Instalasi dependency gagal. Baca pesan di atas.
pause

:end
endlocal
