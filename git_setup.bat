@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0"
title Первичная настройка GitHub

echo ==================================================
echo   ШАГ 0. Проверка Git
echo ==================================================
git --version 2>nul
if errorlevel 1 goto nogit
echo   OK
echo.

echo ==================================================
echo   ШАГ 1. Кто подписывает коммиты
echo ==================================================
git config --global user.email "alsukhow@gmail.com"
git config --global user.name "Aleksei Sukhov"
echo   email: alsukhow@gmail.com
echo   name : Aleksei Sukhov
echo.

echo ==================================================
echo   ШАГ 2. Репозиторий и ветка
echo ==================================================
if not exist ".git" git init >nul
git branch -M main >nul 2>&1
git remote remove origin >nul 2>&1
git remote add origin https://github.com/alsukhow/isd_padel.git
echo   remote:
git remote get-url origin
echo.

echo ==================================================
echo   ШАГ 3. Пересборка списка файлов
echo ==================================================
echo   применяю .gitignore начисто...
git rm -r --cached . >nul 2>&1
git add -A
echo   OK
echo.

echo ==================================================
echo   ШАГ 4. ПРОВЕРКА: что уедет на GitHub
echo ==================================================
git diff --cached --name-only > "%TEMP%\pd_staged.txt"
set CNT=0
for /f %%A in ('type "%TEMP%\pd_staged.txt" ^| find /c /v ""') do set CNT=%%A
echo   файлов к отправке: !CNT!
echo.
type "%TEMP%\pd_staged.txt"
echo.
echo   --- проверка на запрещённое ---
set DANGER=
findstr /I /C:"padel.sqlite" "%TEMP%\pd_staged.txt" >nul && set DANGER=1
findstr /I /C:"bookings.csv" "%TEMP%\pd_staged.txt" >nul && set DANGER=1
findstr /I /C:".csv" "%TEMP%\pd_staged.txt" >nul && set DANGER=1
findstr /I /C:".xlsx" "%TEMP%\pd_staged.txt" >nul && set DANGER=1
if defined DANGER goto danger
echo   ЧИСТО: базы, выгрузок и Excel в списке нет
echo.
echo   Нажмите любую клавишу, чтобы отправить. Ctrl+C - отмена.
pause >nul

echo.
echo ==================================================
echo   ШАГ 5. Коммит
echo ==================================================
git commit -m "padel tracking system"
if errorlevel 1 echo   [i] Новый коммит не создан - вероятно, всё уже закоммичено. Иду дальше.
echo.

echo ==================================================
echo   ШАГ 6. Отправка на GitHub
echo ==================================================
echo   Может открыться окно входа в GitHub.
echo   Авторизуйтесь в браузере и вернитесь сюда.
echo.
git push -u origin main
if errorlevel 1 goto pushfail
echo.
echo ==================================================
echo   ГОТОВО
echo ==================================================
echo.
echo Осталось включить сайт, один раз:
echo.
echo   1. Откройте https://github.com/alsukhow/isd_padel/settings/pages
echo   2. Source : Deploy from a branch
echo   3. Branch : main,  папка:  /docs
echo   4. Save
echo.
echo Через 1-2 минуты дашборд будет здесь:
echo   https://alsukhow.github.io/isd_padel/
echo.
echo Дальше каждую неделю: run_weekly.bat, потом git_update.bat
echo.
goto end

:nogit
echo.
echo   Git не установлен.
echo   Поставьте: https://git-scm.com/download/win
echo   Настройки в установщике оставляйте по умолчанию,
echo   затем запустите этот файл снова.
echo.
goto end

:danger
echo.
echo ==================================================
echo   СТОП: в списке есть данные, которые нельзя публиковать
echo ==================================================
echo.
echo В отправку попал файл базы или выгрузка. Там имена
echo клиентов и номера WhatsApp. Ничего не отправлено.
echo.
echo Покажите этот экран - поправлю .gitignore.
echo.
goto end

:pushfail
echo.
echo ==================================================
echo   Отправка не удалась
echo ==================================================
echo.
echo  1. Если не прошла авторизация, выполните здесь:
echo        git config --global credential.helper manager
echo     и запустите файл снова.
echo.
echo  2. Если в репозитории уже есть коммиты, выполните:
echo        git pull --rebase origin main
echo        git push -u origin main
echo.
echo  3. Проверьте адрес репозитория:
git remote get-url origin
echo.
echo Покажите этот экран целиком.
echo.

:end
echo.
pause
