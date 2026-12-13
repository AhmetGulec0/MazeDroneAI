import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
files=[p for p in ROOT.rglob('*') if p.is_file() and not set(p.relative_to(ROOT).parts)&{'.git','.venv','backups','logs','__pycache__','.pytest_cache'}]
archive=ROOT/'backups'/('phase2-source-results-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'.zip')
manifest={}
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in files:
        data=p.read_bytes()
        name=p.relative_to(ROOT).as_posix()
        z.writestr(name,data)
        manifest[name]=hashlib.sha256(data).hexdigest()
    z.writestr('SNAPSHOT_MANIFEST.json',json.dumps(manifest,indent=2))
assert zipfile.ZipFile(archive).testzip() is None
print(archive)
print(len(files),'source and result files preserved; live logs excluded explicitly')
