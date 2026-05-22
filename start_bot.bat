@echo off
chcp 65001 > nul
title Tracker Habits Bot
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [!] Virtual environment not found.
    echo Run these commands once in PowerShell:
    echo     python -m venv .venv
    echo     .venv\Scripts\activate
    echo     pip install -r requirements.txt
    pause
    exit /b 1
)

echo === Starting bot ===
echo To stop: press Ctrl+C or close the window.
echo.

".venv\Scripts\python.exe" bot.py

echo.
echo === Bot stopped ===
pause
