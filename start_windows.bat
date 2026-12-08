@echo off
cd /d "%~dp0"
python -m mobility.pipeline
if errorlevel 1 exit /b 1
start "TransitScope browser" http://127.0.0.1:8501
python -m mobility.server
pause
