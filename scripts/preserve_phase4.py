"""Streaming archive of source, models, datasets, evidence and compiled dashboard."""
import hashlib,json,zipfile
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while chunk:=f.read(1024*1024):h.update(chunk)
    return h.hexdigest()
def main():
    excluded={'.git','.venv','node_modules','backups','logs','__pycache__','.pytest_cache'}
    files=[p for p in ROOT.rglob('*') if p.is_file() and not set(p.relative_to(ROOT).parts)&excluded]
    old=ROOT/'backups/phase3-completed-20261210T172342021344.zip';files.append(old)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f');target=ROOT/'backups'/f'phase4-preserved-{stamp}.zip';manifest={}
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED) as z:
        for p in files:
            name=p.relative_to(ROOT).as_posix();manifest[name]=dict(bytes=p.stat().st_size,sha256=sha(p));z.write(p,name)
        z.writestr('SNAPSHOT_MANIFEST.json',json.dumps(manifest,indent=2))
    with zipfile.ZipFile(target) as z:assert z.testzip() is None
    result=dict(archive=target.relative_to(ROOT).as_posix(),sha256=sha(target),bytes=target.stat().st_size,files=len(manifest),zip_ok=True)
    out=ROOT/'results/phase4/backups';out.mkdir(exist_ok=True);(out/(stamp+'.json')).write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
