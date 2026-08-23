@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ============================================
echo   Padel Tracking System - обновление
echo ============================================
echo.

call :findpy
if not defined PY goto nopython
echo Python: %PY%
%PY% -c "import pandas, numpy, openpyxl" >nul 2>&1
if errorlevel 1 goto nolibs
echo.

if not exist "data" mkdir "data"

echo --- 1/4 Сборка базы из выгрузок ---
%PY% padel_etl.py
if errorlevel 1 goto err
echo.

echo --- 2/4 Дашборд ---
%PY% padel_dashboard.py
if errorlevel 1 goto err
echo.

echo --- 3/4 Недельный отчёт ---
%PY% weekly_report.py
if errorlevel 1 goto err
echo.

echo --- 4/4 Сборка docs\ для онлайн-версии ---
%PY% publish.py
if errorlevel 1 goto err
echo.

echo ============================================
echo   Готово
echo ============================================
echo.
echo Чтобы обновить сайт, выполните в этой папке:
echo    git add docs
echo    git commit -m "data update"
echo    git push
echo.
echo Открываю дашборд...
start "" "Padel_Dashboard.html"
goto end

:findpy
set "PY="
py -3 --version >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if defined PY exit /b
python --version >nul 2>&1
if not errorlevel 1 set "PY=python"
if defined PY exit /b
python3 --version >nul 2>&1
if not errorlevel 1 set "PY=python3"
exit /b

:nopython
echo ============================================
echo   Python не установлен
echo ============================================
echo.
echo Сообщение про Microsoft Store означает, что в системе
echo лежит только заглушка, а самого Python нет.
echo.
echo Установите его один раз:
echo.
echo   1. Откройте https://www.python.org/downloads/windows/
echo   2. Скачайте "Windows installer (64-bit)"
echo   3. В первом окне установщика ОБЯЗАТЕЛЬНО отметьте
echo      галочку "Add python.exe to PATH" внизу
echo   4. Нажмите Install Now
echo   5. Закройте это окно и запустите run_weekly.bat снова
echo.
echo Затем один раз установите библиотеки - откройте
echo PowerShell в этой папке и выполните:
echo.
echo   py -m pip install pandas numpy openpyxl
echo.
goto end

:nolibs
echo.
echo ============================================
echo   Не хватает библиотек Python
echo ============================================
echo.
echo Выполните один раз в этом же окне:
echo.
echo   %PY% -m pip install pandas numpy openpyxl
echo.
echo Потом запустите run_weekly.bat снова.
echo.
goto end

:err
echo.
echo ============================================
echo   ОШИБКА
echo ============================================
echo.
echo Проверьте:
echo  - установлены ли библиотеки:
echo      py -m pip install pandas numpy openpyxl
echo  - лежат ли выгрузки PAIC в папке data\
echo.

:end
echo.
pause
