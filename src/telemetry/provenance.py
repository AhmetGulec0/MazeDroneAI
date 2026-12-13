"""Immutable runtime source manifest; never supplied to the model."""
import hashlib
import json
import zipfile
from pathlib import Path

def snapshot(root):
    root=Path(root)
    files=list((root/'src').rglob('*.py'))
    files += [root/name for name in ['scripts/run_mission.py','scripts/demo.sh','scripts/start_demo.ps1',
        'scripts/tiny_worker.py','scripts/ollama_wsl_bridge.py','scripts/check_telemetry.py','scripts/start_maze.sh',
        'scripts/start_simulation.sh','scripts/stop_simulation.sh','scripts/stop_mission.sh',
        'scripts/simulation_process.py','scripts/simulation_bundle.sh','config/versions.json','config/tinystories_active.json',
        'requirements.txt','config/requirements-training.lock','vendor/llama2c/model.py','vendor/llama2c/LICENSE']]
    files += list((root/'config/mazes').glob('*.json'))+list((root/'worlds').glob('*.sdf'))
    contents={p.relative_to(root).as_posix():p.read_bytes() for p in files if p.is_file()}
    hashes={name:hashlib.sha256(value).hexdigest() for name,value in sorted(contents.items())}
    canonical=json.dumps(hashes,sort_keys=True,separators=(',',':')).encode()
    signature=hashlib.sha256(canonical).hexdigest()
    folder=root/'results/phase3/frozen'/signature
    folder.mkdir(parents=True,exist_ok=True)
    if not (folder/'source.zip').exists():
        with zipfile.ZipFile(folder/'source.zip','x',zipfile.ZIP_DEFLATED) as archive:
            for name,value in contents.items():archive.writestr(name,value)
        (folder/'manifest.json').write_text(json.dumps(dict(signature=signature,files=hashes),indent=2))
    return signature,folder/'manifest.json'
