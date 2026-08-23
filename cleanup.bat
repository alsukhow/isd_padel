@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ============================================
echo   Уборка папки Padel Dashboard
echo ============================================
echo.
echo Ничего не удаляется. Устаревшее переезжает
echo в archive\, оттуда всегда можно достать.
echo.
pause
echo.

if not exist "archive" mkdir "archive"
if not exist "archive\decks" mkdir "archive\decks"
if not exist "archive\august" mkdir "archive\august"
if not exist "archive\generators" mkdir "archive\generators"
if not exist "archive\meetings" mkdir "archive\meetings"
if not exist "archive\reference" mkdir "archive\reference"
if not exist "data" mkdir "data"

echo --- Старые версии оргструктуры (актуальна v4) ---
call :mv "ISD_Org_AsIs_ToBe.pptx" "archive\decks"
call :mv "ISD_Org_AsIs_ToBe.pdf" "archive\decks"
call :mv "ISD_Org_AsIs_ToBe_v2.pptx" "archive\decks"
call :mv "ISD_Org_AsIs_ToBe_v2.pdf" "archive\decks"
call :mv "ISD_Org_AsIs_ToBe_v3.pptx" "archive\decks"
call :mv "ISD_Org_AsIs_ToBe_v3.pdf" "archive\decks"
call :mv "ISD_Org_Structure.pptx" "archive\decks"
call :mv "ISD_Org_Structure.pdf" "archive\decks"
call :mv "ISD_Оргструктура_v2.xlsx" "archive\decks"
call :mv "ISD_Оргструктура_и_мотивация.xlsx" "archive\decks"
echo.

echo --- Августовский брейншторм (проведён) ---
call :mv "Padel_August_Brainstorm.pdf" "archive\august"
call :mv "Padel_August_Brainstorm_EN.pdf" "archive\august"
call :mv "Padel_August_1_Data_EN.pdf" "archive\august"
call :mv "Padel_August_2_Facilitation_EN.pdf" "archive\august"
echo.

echo --- Скрипты-генераторы (результат уже в файлах) ---
call :mv "onepager.py" "archive\generators"
call :mv "onepager_en.py" "archive\generators"
call :mv "packs_en.py" "archive\generators"
call :mv "deck_org_asis_tobe.js" "archive\generators"
call :mv "offer_faris.js" "archive\generators"
echo.

echo --- Прошедшие ops-встречи ---
call :mv "Ops_Meeting_Script_12-08-2026.html" "archive\meetings"
echo.

echo --- Справочное ---
call :mv "syltek_example.xlsx" "archive\reference"
call :mv "ISD_ PnL_Jun_26_RS.xlsx" "archive\reference"
echo.

echo --- Выгрузки бронирований в data\ ---
call :mv "Archive from PAIC.csv" "data"
call :mv "Reservations (17)_from Playtomic.csv" "data"
call :mv "Reservations (18)_from Playtomic.csv" "data"
call :mv "ISD Padel bookings 01.08-05.08.csv" "data"
call :mv "ISD Padel bookings 01.08-05.08 v2.csv" "data"
call :mv "ISD Padel bookings finance view export - 03_08_2026 9_30_01 PM.csv" "data"
echo.

echo ============================================
echo   Готово
echo ============================================
echo.
echo В корне остались только актуальные файлы.
echo Полный список - в INDEX.md
echo.
echo ВАЖНО: запустите один раз run_weekly.bat, чтобы ETL
echo пересобрал базу из нового расположения выгрузок.
echo.
goto end

:mv
if not exist %1 exit /b
move /Y %1 %2 >nul 2>&1
if errorlevel 1 (echo   [!] не удалось: %~1) else (echo   перенесено: %~1)
exit /b

:end
echo.
pause
