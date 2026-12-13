"""Durable final checks, isolated environments. Does not start flight/training."""
import hashlib,json,subprocess,sys,zipfile
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
    dest=ROOT/'results/phase4/verification'/stamp;dest.mkdir(parents=True)
    commands=[('windows-regression',[str(ROOT/'.venv/Scripts/python.exe'),'-m','pytest','tests','-q']),
        ('ubuntu-regression',['wsl','-d','Ubuntu-24.04','-u','mazedrone','--','bash','-lc','cd /mnt/c/ProjeX/MazeDroneAI && ~/MazeDroneAI/.venv/bin/python -m pytest tests -q']),
        ('real-pytorch',['wsl','-d','Ubuntu-24.04','-u','mazedrone','--','bash','-lc','cd /mnt/c/ProjeX/MazeDroneAI && ~/MazeDroneAI/training-venv/bin/python -m pytest tests/test_phase3_real_model.py tests/test_phase4_real_model.py -q']),
        ('dashboard-api',['wsl','-d','Ubuntu-24.04','-u','mazedrone','--','bash','-lc','cd /mnt/c/ProjeX/MazeDroneAI && ~/MazeDroneAI/dashboard-venv/bin/python -m pytest tests/test_dashboard.py -q']),
        ('phase2-preservation',[str(ROOT/'.venv/Scripts/python.exe'),'scripts/verify_phase2_preservation.py']),
        ('frontend-build',['npm.cmd','run','build','--prefix','dashboard/frontend'])]
    result=[]
    for name,argv in commands:
        p=subprocess.run(argv,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (dest/f'{name}.log').write_bytes(p.stdout)
        result.append(dict(name=name,exit_code=p.returncode,log=(dest/f'{name}.log').relative_to(ROOT).as_posix()))
        (dest/'checks.json').write_text(json.dumps(result,indent=2));print(name,p.returncode,flush=True)
    old=ROOT/'backups/phase3-completed-20261210T172342021344.zip'
    with zipfile.ZipFile(old) as z:
        integrity=dict(path=old.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(old.read_bytes()).hexdigest(),zip_ok=z.testzip() is None,
            original_hash='de0ac3e800c84d83a6b8bf788cd0ea6ad3fe6be58a363a10d2ad4ca0b685c209')
        integrity['unchanged']=integrity['sha256']==integrity['original_hash']
    (dest/'phase3-backup.json').write_text(json.dumps(integrity,indent=2))
    return int(any(r['exit_code'] for r in result) or not integrity['unchanged'])
if __name__=='__main__':raise SystemExit(main())
