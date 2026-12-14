@echo off
setlocal
wsl.exe -d Ubuntu-24.04 -u mazedrone --cd "%~dp0." -- bash -lc "mkdir -p logs && exec ~/MazeDroneAI/.venv/bin/python integrations/ardupilot_sitl/run_maze.py --maze easy_v2 --timeout 325 --max-decisions 60 --gui"
set "flight_exit=%errorlevel%"
if not "%flight_exit%"=="0" pause
exit /b %flight_exit%
