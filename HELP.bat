@echo off
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\install.ps1" -ReportOnly
if not defined NO_PAUSE pause
