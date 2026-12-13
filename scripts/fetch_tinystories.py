"""Fetch pinned original artifacts; refuse to overwrite differing local weights."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1]
sources=json.loads((ROOT/'config/tinystories_sources.json').read_text())
checks=json.loads((ROOT/'config/tinystories_checksums.json').read_text())
for name,expected in checks.items():
    target=ROOT/'models/tinystories/original'/name
    if target.exists():
        if hashlib.sha256(target.read_bytes()).hexdigest()!=expected:
            raise ValueError('Existing original artifact differs; preserved without overwrite: '+str(target))
    else:
        url=f"https://huggingface.co/karpathy/tinyllamas/resolve/{sources['huggingface_commit']}/stories260K/{name}"
        data=urlopen(url,timeout=60).read()
        if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Download checksum mismatch: '+name)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
    print(name,expected)
