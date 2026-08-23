@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Обновление сайта

echo ==================================================
echo   Публикация обновлённых данных на сайт
echo ==================================================
echo.

git --version >nul 2>&1
if errorlevel 1 goto nogit
if not exist "docs\dashboard.html" goto nodocs

echo --- Что изменилось ---
git add -A docs
git status --short docs
echo.

git diff --cached --quiet docs
if not errorlevel 1 goto nochange

echo --- Коммит и отправка ---
git commit -m "data update"
if errorlevel 1 goto err
git push
if errorlevel 1 goto err
echo.
echo ==================================================
echo   ГОТОВО. Сайт обновится через 1-2 минуты
echo ==================================================
echo.
echo   https://alsukhow.github.io/isd_padel/
echo.
goto end

:nochange
echo   Изменений в docs\ нет. Сначала запустите run_weekly.bat
goto end

:nodocs
echo   Папки docs\ нет. Сначала запустите run_weekly.bat
goto end

:nogit
echo   Git не установлен: https://git-scm.com/download/win
goto end

:err
echo.
echo   Не получилось. Покажите этот экран.
echo.

:end
echo.
pause
