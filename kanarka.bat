@echo off
chcp 65001 >nul
cd /d "%~dp0"
call venv\Scripts\activate

:loop
::if exist wan_ip.txt del wan_ip.txt

python kanarka.py
if errorlevel 1 goto failed
::if not exist wan_ip.txt goto failed

::set /p WAN_IP=<wan_ip.txt
::echo === WAN IP пристрою: %WAN_IP%

python mavlink_test.py ::%WAN_IP%
if errorlevel 1 goto failed

echo === ПРИСТРІЙ ПРОЙШОВ УСІ ПЕРЕВІРКИ
goto next

:failed
echo === ПЕРЕВІРКА НЕ ПРОЙДЕНА

:next
echo Підключи наступний пристрій і натисни будь-яку клавішу...
pause >nul
goto loop

pause