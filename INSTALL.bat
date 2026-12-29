@echo off
chcp 65001 >nul
title 3D Stories - install
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\install.ps1" %*
set R=%errorlevel%
if not defined NO_PAUSE pause
exit /b %R%
