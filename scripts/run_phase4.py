import argparse
import asyncio
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.phase4.mission import Phase4Mission
parser=argparse.ArgumentParser()
parser.add_argument('--maze',choices=['easy','medium','hard'],default='easy')
parser.add_argument('--model',choices=['gemma','tinystories','classical'],default='tinystories')
parser.add_argument('--mode',choices=['navigate','takeoff-test'],default='navigate')
parser.add_argument('--timeout',type=float,default=900)
parser.add_argument('--checkpoint',type=Path)
args=parser.parse_args()
raise SystemExit(asyncio.run(Phase4Mission(args.maze,args.model,args.mode,args.timeout,args.checkpoint).run()))
