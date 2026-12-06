@echo off
chcp 65001 >nul
pushd "%~dp0..\.."
set "PYTHON=D:\SoftWare\Anaconda\install\python.exe"
if not exist "%PYTHON%" (
  echo Windows Conda Python not found: %PYTHON%
  popd
  pause
  exit /b 1
)
"%PYTHON%" -B -X utf8 -m intent_demand.dialogue --isolated-shopping
popd
pause
