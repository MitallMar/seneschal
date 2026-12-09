@echo off
chcp 65001 >nul
title Запуск: Unreal - Blender - Claude
setlocal

rem ================== Пути ==================
set "UE_EXE=C:\Users\Admin\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"
set "UE_PROJECT=C:\Polyana\Unreal\Polyana\Polyana.uproject"
set "BLENDER_EXE=C:\Program Files\Blender Foundation\Blender 5.2\blender-launcher.exe"
set "CLAUDE_APP=shell:AppsFolder\Claude_pzs8sxrjxfjjc!Claude"

rem Порты, которые открывают связи с Claude:
rem   Unreal MCP  - 8000 (сервер стартует сам при открытии проекта)
rem   Blender MCP - 9876 (сервер стартует сам при запуске Blender)
set "UE_PORT=8000"
set "BL_PORT=9876"

rem Сколько ждать готовности, в секундах
set "UE_WAIT=600"
set "BL_WAIT=120"

echo.
echo ============================================
echo   1/3  Unreal Engine (проект Полянка)
echo ============================================
call :is_running UnrealEditor
if %errorlevel%==0 (
    echo Unreal уже открыт - новый не запускаю.
) else (
    if not exist "%UE_EXE%" ( echo [!] Не найден Unreal: "%UE_EXE%" & goto :blender )
    echo Открываю проект...
    start "" "%UE_EXE%" "%UE_PROJECT%"
)
echo Жду, пока Unreal поднимет связь (порт %UE_PORT%), до %UE_WAIT% с...
call :wait_port %UE_PORT% %UE_WAIT%
if %errorlevel%==0 (
    echo Unreal готов.
) else (
    echo [!] Связь Unreal не поднялась за отведённое время.
    echo     В Unreal: Окно - Журнал вывода, в поле Cmd ввести:
    echo     ModelContextProtocol.StartServer
    echo     Продолжаю запуск остального.
)

:blender
echo.
echo ============================================
echo   2/3  Blender
echo ============================================
call :is_running blender
if %errorlevel%==0 (
    echo Blender уже открыт - новый не запускаю.
) else (
    if not exist "%BLENDER_EXE%" ( echo [!] Не найден Blender: "%BLENDER_EXE%" & goto :claude )
    echo Запускаю Blender...
    start "" "%BLENDER_EXE%"
)
echo Жду, пока Blender поднимет связь (порт %BL_PORT%), до %BL_WAIT% с...
call :wait_port %BL_PORT% %BL_WAIT%
if %errorlevel%==0 (
    echo Blender готов.
) else (
    echo [!] Связь Blender не поднялась. В Blender: клавиша N в окне 3D,
    echo     вкладка MCP for Blender - кнопка Connect to MCP server.
)

:claude
echo.
echo ============================================
echo   3/3  Claude
echo ============================================
call :is_running claude
if %errorlevel%==0 (
    echo Claude уже открыт. Чтобы он подхватил Unreal и Blender,
    echo его нужно перезапустить.
    choice /C YN /T 15 /D Y /M "Перезапустить Claude? (Y - да, N - нет; через 15 с - да)"
    if errorlevel 2 goto :done
    echo Закрываю Claude...
    taskkill /IM claude.exe /T >nul 2>&1
    timeout /t 5 /nobreak >nul
    call :is_running claude
    if not errorlevel 1 (
        taskkill /IM claude.exe /T /F >nul 2>&1
        timeout /t 3 /nobreak >nul
    )
)
echo Запускаю Claude...
start "" explorer.exe "%CLAUDE_APP%"

:done
echo.
echo Готово. Окно закроется через 10 секунд.
timeout /t 10 >nul
exit /b 0


rem ---------- Проверка: запущен ли процесс (имя без .exe) ----------
:is_running
powershell -NoProfile -Command "if (Get-Process -Name '%~1' -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }"
exit /b %errorlevel%

rem ---------- Ожидание порта: %1 - порт, %2 - максимум секунд ----------
:wait_port
powershell -NoProfile -Command "$end=(Get-Date).AddSeconds(%~2); while((Get-Date) -lt $end){ if(Get-NetTCPConnection -LocalPort %~1 -State Listen -ErrorAction SilentlyContinue){ exit 0 }; Start-Sleep -Seconds 3 }; exit 1"
exit /b %errorlevel%
