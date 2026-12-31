@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" (
    if exist "%~dp0native\hud.enabled" (
        powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0native\direct.ps1" Point
        if errorlevel 1 goto failed
        exit /b 0
    )
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0native\direct.ps1" Start
    if errorlevel 1 goto failed
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0native\direct.ps1" Run
) else (
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0native\direct.ps1" %*
)
if not errorlevel 1 exit /b 0
:failed
pause
exit /b 1
