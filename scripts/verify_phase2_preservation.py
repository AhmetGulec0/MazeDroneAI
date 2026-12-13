"""Verify protected Phase 2 evidence/worlds/tests against the pre-Phase 3 archive."""
import hashlib
import json
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
archive=ROOT/'backups/phase2-source-results-20261210T120206.zip'
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    manifest=json.loads(z.read('SNAPSHOT_MANIFEST.json'))
prefixes=('worlds/','config/mazes/','results/phase2/','tests/','src/drone/','src/safety/','src/sensors/')
names={'docs/PHASE1_REPORT.md','docs/PHASE2_REPORT.md','requirements.txt','config/versions.json'}
protected=[name for name in manifest if name.startswith(prefixes) or name in names]
changed=[name for name in protected if not (ROOT/name).is_file() or hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=manifest[name]]
result=dict(archive=str(archive.relative_to(ROOT)),archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
            protected_files=len(protected),changed=changed,files=protected)
(ROOT/'results/phase3/phase2-preservation-check.json').write_text(json.dumps(result,indent=2))
print(json.dumps(dict(protected_files=len(protected),changed=changed)))
if changed:raise SystemExit(1)
