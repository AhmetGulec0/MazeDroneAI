@echo off
wsl.exe -d Ubuntu-24.04 -u mazedrone --cd C:\ProjeX\MazeDroneAI -- bash -lc "mkdir -p logs && exec ~/MazeDroneAI/.venv/bin/python integrations/ardupilot_sitl/run_maze.py --maze easy_v2 --timeout 290 --max-decisions 60 --gui"
if errorlevel 1 pause
