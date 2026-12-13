"""Single local Windows HTTP request over stdin/stdout for the WSL bridge."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.llm.client import api

request = json.load(sys.stdin)
if request['path'] not in ('/api/version', '/api/tags', '/api/ps', '/api/generate'):
    raise SystemExit('Unsupported bridge route')
json.dump(api('http://127.0.0.1:11434', request['path'], request.get('payload'), 120), sys.stdout)
