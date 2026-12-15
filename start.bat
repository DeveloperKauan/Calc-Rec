@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel% equ 0 (
  py -3 tools\serve_market.py --open
) else (
  python tools\serve_market.py --open
)
pause
