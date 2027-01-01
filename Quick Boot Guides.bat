@echo off
rem Quick Boot Guides (2026-11-25): the game opens on Tutorial > GUIDES, the title and its menus gone through by
rem keys as soon as each is up (the keyboard is yours again once GUIDES is open; any wrong page stops it).
rem = the launcher's Quick Launch (update included) + BROS_QUICKBOOT=guides, read by replay.dll.
setlocal
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY ( where python >nul 2>nul && set "PY=python" )
if not defined PY (
  echo   Python was not found on this PC. Start the launcher once, then try again.
  pause
  exit /b 1
)
set BROS_QUICKBOOT=guides
%PY% "Bleach Rebirth of Souls Community Patch.py" --quick "ReBalance of Souls V2.1" --boot title
if errorlevel 1 pause
