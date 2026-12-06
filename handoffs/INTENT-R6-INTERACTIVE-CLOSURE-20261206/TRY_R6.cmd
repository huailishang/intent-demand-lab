@echo off
chcp 65001 >nul
pushd "%~dp0..\.."
set "PYTHON=D:\SoftWare\Anaconda\workspace\.conda\envs\agent\python.exe"
if not exist "%PYTHON%" (
  echo Windows native agent Conda Python not found.
  popd
  pause
  exit /b 1
)
if /I "%~1"=="offline" (
  "%PYTHON%" -B -X utf8 -m intent_demand.dialogue --isolated-shopping
) else (
  "%PYTHON%" -B -X utf8 -m intent_demand.dialogue --chat-manual --isolated-shopping
)
set "RC=%ERRORLEVEL%"
popd
pause
exit /b %RC%
