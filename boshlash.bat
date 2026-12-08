@echo off
chcp 65001 >nul
echo ========================================================
echo   ▶️ BUGUNGI DARSNI BOSHLASH (AVTO-SHABLON + VS CODE)
echo ========================================================
cd /d "%~dp0"
python tracker\discipline_bot.py --start-lesson
