@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || goto folder_error
title Typing Tutor
set "PYTHONHOME="
set "PYTHONPATH="
if not exist ".venv\typing-tutor.ready" goto setup
if not exist ".venv\Scripts\python.exe" goto setup
echo Starting Typing Tutor. Keep this window open. Press Ctrl+C here to stop.
".venv\Scripts\python.exe" -u run.py --open-browser
if errorlevel 1 goto failed
popd
exit /b 0

:setup
echo Please run setup.bat successfully before starting Typing Tutor.
goto done
:failed
echo Startup failed. See the message above and the troubleshooting section in README.md.
:done
popd
pause
exit /b 1
:folder_error
echo Could not open the application folder. Extract the entire ZIP first.
pause
exit /b 1
