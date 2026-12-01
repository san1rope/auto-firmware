@echo off
chcp 65001 >nul
cd /d "%~dp0"
call venv\Scripts\activate

:loop

python app/jarvis.py
if errorlevel 1 goto failed

echo === ПРИСТРІЙ ПРОЙШОВ УСІ ПЕРЕВІРКИ
goto next

failed
echo === ПЕРЕВІРКА НЕ ПРОЙДЕНА
pause

:next
echo Підключи наступний пристрій і натисни будь-яку клавішу...
pause >nul
goto loop

pause