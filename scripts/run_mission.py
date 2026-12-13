import argparse
import asyncio
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.navigation.mission import Mission

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--maze',choices=['easy','medium','hard'],default='easy')
    parser.add_argument('--mode',choices=['navigate','flight-test','llm-failure-test'],default='navigate')
    parser.add_argument('--timeout',type=float,default=600)
    parser.add_argument('--model',choices=['legacy','gemma','tinystories','classical'],default='legacy')
    args = parser.parse_args()
    if args.model=='legacy':mission=Mission(args.maze,args.mode,args.timeout)
    else:
        from src.navigation.phase3 import MemoryMission
        mission=MemoryMission(args.maze,args.mode,args.timeout,args.model)
    raise SystemExit(asyncio.run(mission.run()))
