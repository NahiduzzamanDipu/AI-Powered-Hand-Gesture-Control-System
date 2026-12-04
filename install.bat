@echo off
setlocal
cd /d "%~dp0"
set "PYTHON_EXE="
for %%V in (3.13 3.12 3.11) do (
  if not defined PYTHON_EXE (
    py -%%V --version >nul 2>&1
    if not errorlevel 1 set "PYTHON_EXE=py -%%V"
  )
)
if not defined PYTHON_EXE (
  echo Python 3.11 or newer is required. Install Python 3.11, 3.12, or 3.13 and enable the Python launcher.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" %PYTHON_EXE% -m venv .venv
if errorlevel 1 goto :failed
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto :failed
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto :failed
if not exist "assets" mkdir "assets"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; Invoke-WebRequest -Uri 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task' -OutFile '%CD%\assets\hand_landmarker.task'"
if errorlevel 1 goto :failed
echo.
echo Setup complete. Start the controller with run.bat.
pause
exit /b 0
:failed
echo.
echo Setup failed. Check the error above and confirm Python 3.11-3.13 is installed.
pause
exit /b 1
