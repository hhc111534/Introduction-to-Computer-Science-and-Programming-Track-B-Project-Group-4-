@echo off
chcp 65001 >nul
title Paper Reader
cd /d "%~dp0"

python desktop.py
if errorlevel 1 (
  echo.
  echo Failed to start. Install dependencies with:
  echo     pip install pywebview
  echo.
  pause
)
