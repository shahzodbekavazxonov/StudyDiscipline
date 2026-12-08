@echo off
chcp 65001 >nul
cd /d "%~dp0"
python tracker\dashboard_gen.py
start "" "%~dp0dashboard.html"
