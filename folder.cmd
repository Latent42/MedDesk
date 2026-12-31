@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0native\direct.ps1" Folder %*
if errorlevel 1 pause
