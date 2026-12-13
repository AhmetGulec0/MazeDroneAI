"""After the suite is idle, preserve source, datasets, checkpoints and all evidence."""
import hashlib
import json
import zipfile
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def digest(path):
    sha=hashlib.sha256()
    with path.open('rb') as stream:
        while chunk:=stream.read(1024*1024):sha.update(chunk)
    return sha.hexdigest()

def main():
    excluded={'.git','.venv','backups','logs','__pycache__','.pytest_cache'}
    files=[p for p in ROOT.rglob('*') if p.is_file() and not set(p.relative_to(ROOT).parts)&excluded]
    phase2_backup=ROOT/'backups/phase2-source-results-20261210T120206.zip'
    if phase2_backup.exists():files.append(phase2_backup)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
    archive=ROOT/'backups'/f'phase3-completed-{stamp}.zip'
    manifest={}
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for path in files:
            name=path.relative_to(ROOT).as_posix()
            manifest[name]=dict(bytes=path.stat().st_size,sha256=digest(path))
            z.write(path,name)
        z.writestr('SNAPSHOT_MANIFEST.json',json.dumps(manifest,indent=2))
    with zipfile.ZipFile(archive) as z:assert z.testzip() is None
    result=dict(archive=str(archive.relative_to(ROOT)),bytes=archive.stat().st_size,sha256=digest(archive),
                preserved_files=len(files),live_logs_excluded=True,checkpoint_and_datasets_included=True)
    result['original_phase2_backup_included']=phase2_backup.exists()
    (ROOT/'results/phase3/completion-archive.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result),flush=True)

if __name__=='__main__':main()
