@echo off
cd /d "%~dp0"
start "" pythonw servidor.py
timeout /t 2 > nul
start "" "http://127.0.0.1:8731/"
