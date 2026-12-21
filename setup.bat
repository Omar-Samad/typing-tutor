@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || goto folder_error
title Typing Tutor Setup
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "PYTHONHOME="
set "PYTHONPATH="
set "PY=.venv\Scripts\python.exe"
set "CHECK=import sys,sysconfig,sqlite3;sys.exit(0 if sys.version_info[:2]==(3,14) and sysconfig.get_platform()=='win-amd64' and not sysconfig.get_config_var('Py_GIL_DISABLED') and sqlite3.sqlite_version_info>=(3,37) else 1)"
echo [1/4] Checking Python 3.14 for Windows x64...
if exist "%PY%" goto check_env
py -3.14 -c "%CHECK%" >nul 2>&1
if not errorlevel 1 goto launcher
python -c "%CHECK%" >nul 2>&1
if errorlevel 1 goto missing
python -m venv .venv
if errorlevel 1 goto env_error
goto check_env

:launcher
py -3.14 -m venv .venv
if errorlevel 1 goto env_error

:check_env
"%PY%" -c "%CHECK%" >nul 2>&1
if errorlevel 1 goto env_error
echo [2/4] Installing dependencies...
if exist "wheels\*.whl" goto offline
echo No bundled packages found. Using the online package index.
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto pip_error
goto validate

:offline
echo Using bundled packages offline.
"%PY%" -m pip install --no-index --no-cache-dir --find-links ".\wheels" -r requirements.txt
if errorlevel 1 goto pip_error

:validate
"%PY%" -m pip check
if errorlevel 1 goto pip_error
echo [3/4] Checking lessons and practice content...
"%PY%" -m flask --app app check-practice
if errorlevel 1 goto content_error
"%PY%" -c "from app import create_app;import sys;sys.exit(0 if create_app().extensions['lessons'] else 1)"
if errorlevel 1 goto content_error
echo [4/4] Preparing the local database...
"%PY%" -m flask --app app init-db
if errorlevel 1 goto db_error
echo ready> ".venv\typing-tutor.ready"
if errorlevel 1 goto env_error
echo Setup complete. Double-click start.bat to open Typing Tutor.
popd
pause
exit /b 0

:missing
echo Install standard Python 3.14 for Windows x64 from https://www.python.org/downloads/windows/
echo Include pip and the Python launcher or add Python to PATH. Then run setup.bat again.
goto failed
:env_error
echo Cannot create or use .venv. Check folder permissions and Python 3.14 x64.
echo If this folder moved, rename .venv and run setup.bat again. Keep instance intact.
goto failed
:pip_error
echo Could not install packages. Check the wheels folder or your internet connection.
goto failed
:content_error
echo Cannot load all lessons and practice files. Check the data folder and messages above.
goto failed
:db_error
echo Database setup failed. Keep your instance folder and follow the README troubleshooting steps.
:failed
popd
:folder_error
echo Setup failed. Extract the entire project to a writable folder and try again.
pause
exit /b 1
