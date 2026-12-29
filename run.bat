@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PY="
for /d %%d in ("programs\python\cpython-3.12.*") do if exist "%%d\python.exe" set "PY=%%d\python.exe"
if not defined PY (
  echo Not installed yet: open INSTALL.bat first.
  if "%~1"=="" pause
  exit /b 1
)
set PYTHONHOME=
set PYTHONPATH=
set PYTHONNOUSERSITE=1
set PYTHONUTF8=1
"%PY%" style\make.py %*
set R=%errorlevel%
if "%~1"=="" pause
exit /b %R%
