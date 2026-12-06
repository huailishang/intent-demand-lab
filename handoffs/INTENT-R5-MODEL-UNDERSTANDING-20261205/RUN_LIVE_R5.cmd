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
"%PYTHON%" -B -X utf8 "%~dp0run_live_r5.py" --live
set "RC=%ERRORLEVEL%"
popd
echo Exit: %RC%
pause
exit /b %RC%
