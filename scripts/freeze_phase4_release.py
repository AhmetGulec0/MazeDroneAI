"""Hash final code/settings separately from the preserved navigation cohort hash."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.phase4.runtime import source_snapshot
files=[ROOT/name for name in ('pyproject.toml','requirements.txt','.gitignore') if (ROOT/name).is_file()]
for name in ('src','scripts','dashboard','config','worlds','assets','vendor'):
    for path in (ROOT/name).rglob('*'):
        if not path.is_file() or set(path.relative_to(ROOT).parts)&{'node_modules','__pycache__','dist','.git','.venv'}:continue
        if path.name=='Makefile' or path.suffix in {'.py','.sh','.ps1','.tsx','.ts','.css','.json','.sdf','.config','.html','.txt','.toml','.lock','.c','.h','.cu'}:files.append(path)
hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
digest=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
active=json.loads((ROOT/'config/phase4/tinystories_active.json').read_text())
assert hashlib.sha256((ROOT/active['checkpoint']).read_bytes()).hexdigest()==active['sha256']
result=dict(release_source_sha256=digest,navigation_source_sha256=source_snapshot(),checkpoint_sha256=active['sha256'],
    scope='Code, scripts, frontend source/package locks, configuration, worlds and assets. Dist/data/models/results/docs are separately preserved by archive manifest.',files=hashes)
out=ROOT/'results/phase4/releases';out.mkdir(exist_ok=True)
target=out/(digest+'.json')
if not target.exists():target.write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!='files'}))
