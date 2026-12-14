@echo off
chcp 65001 >nul
pushd "%~dp0"
set "PYTHON=D:\SoftWare\Anaconda\workspace\.conda\envs\agent\python.exe"
if not exist "%PYTHON%" (
  echo Windows native agent Python not found.
  popd
  pause
  exit /b 1
)
echo 1. Self-service paired trial
echo 2. Product research paired trial
set /p "CHOICE=Choose 1 or 2: "
if "%CHOICE%"=="1" (
  "%PYTHON%" -B -X utf8 pair_trial.py --path self
) else if "%CHOICE%"=="2" (
  "%PYTHON%" -B -X utf8 pair_trial.py --path research
) else (
  echo Invalid choice.
)
popd
pause
