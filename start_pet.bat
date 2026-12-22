@echo off
rem Double-click to start her. To close: right-click her, then Close (or click her and press Esc).
cd /d "%~dp0"
where pyw >nul 2>nul
if errorlevel 1 (
  echo Python was not found on this PC. She needs Python 3.13 and the Pillow package.
  pause
  exit /b 1
)
py -3.13 -c "" >nul 2>nul
if errorlevel 1 (start "" pyw -3 pet.pyw) else (start "" pyw -3.13 pet.pyw)
