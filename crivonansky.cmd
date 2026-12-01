@echo off
setlocal
set "ROOT=%~dp0"
set "PYTHONPATH=%ROOT%src;%PYTHONPATH%"
if exist "%ROOT%packs" set "CRIVONANSKY_PACKS=%ROOT%packs"

if exist "%ROOT%.venv\Scripts\python.exe" (
  "%ROOT%.venv\Scripts\python.exe" -m crivonansky %*
) else (
  py -3 -m crivonansky %*
)
exit /b %ERRORLEVEL%
