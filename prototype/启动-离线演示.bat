@echo off
chcp 65001 >nul
title Paper Reader (Mock)
cd /d "%~dp0"

python desktop.py --mock
if errorlevel 1 (
  echo.
  echo Failed to start. Install dependencies with:
  echo     pip install pywebview
  echo.
  pause
)
