@echo off
chcp 65001 >nul
echo ========================================================
echo   🚀 AI/ML KUNLIK DARSNI TOPSHIRISH VA GITHUB'GA YUKLASH
echo ========================================================
cd /d "%~dp0"
python tracker\discipline_bot.py --done --auto-push
echo.
pause
