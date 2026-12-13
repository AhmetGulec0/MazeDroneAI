"""Actual Phase4 checkpoint and held-out topology contracts."""
import hashlib,json
from pathlib import Path
import pytest
pytest.importorskip('torch');pytest.importorskip('sentencepiece')
from src.llm.tiny_engine import TinyEngine
ROOT=Path(__file__).resolve().parents[1]

def test_phase4_actual_checkpoint_and_rare_observable_state():
    m=json.loads((ROOT/'config/phase4/tinystories_active.json').read_text())
    e=TinyEngine(ROOT/m['checkpoint'])
    assert e.digest==m['sha256'] and sum(p.numel() for p in e.model.parameters())==260032
    prompt='s010? e0101 v0202 pB d0 c0 hF aLRBH ='
    if m.get('protocol')=='phase4-edge-marks-parent-allowed-v4':prompt='e0101 v0202 pB aLRBH ='
    assert e.generate(prompt,'LRBH')=='L'
    assert len(e.last_generation['token_ids'])>=2

def test_phase4_split_topologies_and_old_checkpoint_preserved():
    m=json.loads((ROOT/'data/phase4/v3/manifest.json').read_text())
    groups=[set(m[s]['topology_ids']) for s in ('train','validation','test')]
    assert not any(groups[i]&groups[j] for i in range(3) for j in range(i+1,3))
    old=json.loads((ROOT/'config/tinystories_active.json').read_text())
    assert old['sha256']=='c9f9954388e0b616510892e2f2f3b4813ef3efde0ce0d4f9ffe40ece51efd926'
    assert hashlib.sha256((ROOT/old['checkpoint']).read_bytes()).hexdigest()==old['sha256']
    for path in (ROOT/'data/phase3').glob('*/manifest.json'):
        previous=json.loads(path.read_text())
        for s in ('train','validation','test'):assert not set(previous[s]['topology_ids'])&set.union(*groups)

def test_v4_topologies_and_v3_weights_preserved():
    m=json.loads((ROOT/'data/phase4/v4/manifest.json').read_text());v3=json.loads((ROOT/'config/phase4/tinystories_v3.json').read_text())
    assert hashlib.sha256((ROOT/v3['checkpoint']).read_bytes()).hexdigest()==v3['sha256']
    groups=[set(m[s]['topology_ids']) for s in ('train','validation','test')]
    assert min(map(len,groups))>=100 and len(groups[0])>=500
    assert not any(groups[i]&groups[j] for i in range(3) for j in range(i+1,3))
    for path in list((ROOT/'data/phase3').glob('*/manifest.json'))+[ROOT/'data/phase4/v3/manifest.json']:
        old=json.loads(path.read_text())
        for s in ('train','validation','test'):assert not set(old[s]['topology_ids'])&set.union(*groups)

def test_v5_abstract_curriculum_is_separate_from_real_topology_holdouts():
    m=json.loads((ROOT/'data/phase4/v5/manifest.json').read_text())
    assert m['real_flight_rows']==0 and m['train']['curriculum_rows']==4325
    train=set(m['train']['topology_ids']);val=set(m['validation']['topology_ids']);test=set(m['test']['topology_ids'])
    assert not train&val and not train&test and not val&test
    for path in list((ROOT/'data/phase3').glob('*/manifest.json'))+list((ROOT/'data/phase4').glob('v[34]/manifest.json')):
        old=json.loads(path.read_text())
        for s in ('train','validation','test'):assert not set(old[s]['topology_ids'])&(val|test)
    for version in ('v3','v4'):
        old=json.loads((ROOT/f'config/phase4/tinystories_{version}.json').read_text())
        assert hashlib.sha256((ROOT/old['checkpoint']).read_bytes()).hexdigest()==old['sha256']
