import asyncio
import hashlib
import json
from pathlib import Path
import pytest
from src.memory.topology import TopologicalMemory,cardinal
from src.navigation.protocol import encode,features,serialize
from src.navigation.classical import teacher,teacher_v1,ClassicalProvider
from src.llm.factory import make_provider
from src.llm.navigation import NavigationObservation
from scripts.build_navigation_dataset import canonical

def sectors(f=10,l=1.8,r=1.8,b=None):return dict(front_m=f,left_m=l,right_m=r,back_m=b)

def test_same_junction_noise_matches_one_place():
    m=TopologicalMemory();m.observe(0,0,90,sectors());m.observe(.2,-.2,92,sectors())
    assert len(m.nodes)==1

@pytest.mark.parametrize('yaw,expected',[(89,1),(-91,3),(359,0),(181,2)])
def test_heading_tolerance(yaw,expected):assert cardinal(yaw)==expected

def test_unstable_heading_rejected():
    with pytest.raises(ValueError):cardinal(44)

def test_motion_builds_parent_and_observed_edge_only():
    m=TopologicalMemory();m.observe(0,0,90,sectors())
    m.complete('MOVE_FORWARD',0,4)
    c=m.observe(0,4,90,sectors(1.8,1.8,1.8))
    assert c['parent_action']=='TURN_AROUND' and c['dead_end']
    assert c['exits']['TURN_AROUND']['state']=='OPEN'
    assert len(m.nodes)==2
    m.complete('TURN_AROUND',0,4)
    m.observe(0,4,-90,sectors())
    m.complete('MOVE_FORWARD',0,0)
    assert m.nodes[0].visits==2 and m.nodes[0].exits[1].traversals==2

def test_spin_and_rejected_decision_detection():
    m=TopologicalMemory();m.observe(0,0,90,sectors())
    for _ in range(4):m.complete('TURN_LEFT',0,0)
    for _ in range(3):m.failed('MOVE_FORWARD','wall')
    c=m.context()
    assert c['loop']['spinning'] and c['loop']['unsafe_repeat']
    assert c['exits']['MOVE_FORWARD']['failures']==3

def test_revisit_counts_survive_recent_arrival_window():
    m=TopologicalMemory();m.observe(0,0,90,sectors())
    for i in range(1,15):
        m.complete('MOVE_FORWARD',0,i*4);m.observe(0,i*4,90,sectors())
    m.observe(0,56,-90,sectors())
    m.complete('MOVE_FORWARD',0,0)
    assert m.nodes[0].visits==2

def test_memory_has_no_world_or_goal_dependency():
    source=Path('src/memory/topology.py').read_text()
    assert 'config/mazes' not in source and 'goal_world' not in source and '.sdf' not in source

def obs():
    return NavigationObservation(sectors(),90,(0,0),('MOVE_FORWARD','TURN_LEFT','TURN_RIGHT','TURN_AROUND','HOVER'),(),(),{})

def test_compact_serialization_has_no_hidden_geometry():
    f=features(obs());assert f['s']=='100?'
    assert serialize(f)==encode(obs())
    assert 'goal' not in encode(obs())

def test_runtime_allowed_order_matches_training_protocol():
    from dataclasses import replace
    value=obs()
    reordered=replace(value,allowed_actions=('HOVER','MOVE_FORWARD','TURN_LEFT','TURN_RIGHT','TURN_AROUND'))
    assert features(value)['a']==features(reordered)['a']=='FLRBH'

def test_baseline_explicit_not_an_llm_fallback():
    assert make_provider('gemma').kind=='gemma'
    provider=make_provider('classical');assert provider.kind=='classical'
    raw,_=asyncio.run(provider.decide(obs()))
    assert json.loads(raw)['action']=='MOVE_FORWARD'
    with pytest.raises(ValueError):make_provider('silent-fallback')

def test_missing_checkpoint_raises_without_gemma(tmp_path):
    from src.llm.trained_provider import TinyStoriesProvider
    p=TinyStoriesProvider(tmp_path/'missing.pt')
    with pytest.raises(FileNotFoundError):asyncio.run(p.verify())

def test_rotation_reflection_topology_grouping():
    edges=[((0,0),(1,0)),((1,0),(1,1))]
    rotated=[((0,0),(0,1)),((0,1),(-1,1))]
    assert canonical(edges)==canonical(rotated)

def test_dataset_disjoint_and_labels_observable():
    root=Path('data/phase3/v2')
    if not root.exists():pytest.skip('Dataset not generated')
    sets=[]
    for name in ('train','validation','test'):
        rows=[json.loads(x) for x in (root/f'{name}.jsonl').read_text().splitlines()]
        sets.append({r['topology_id'] for r in rows})
        for r in rows:
            assert r['label']==teacher(r['features']) and r['prompt']==serialize(r['features'])
            assert r['source']=='SYNTHETIC_TOPOLOGY_TEACHER'
    assert not sets[0]&sets[1] and not sets[0]&sets[2] and not sets[1]&sets[2]
    for path in Path('config/mazes').glob('*.json'):
        cells=set(map(tuple,json.loads(path.read_text())['cells']))
        identity=canonical([(a,b) for a in cells for b in cells if a<b and abs(a[0]-b[0])+abs(a[1]-b[1])==1])
        assert all(identity not in split for split in sets)

def test_cross_edge_is_closed_before_exhausted_parent():
    f=dict(a='FLRBH',e='1111',v='2221',p='F')
    assert teacher(f)=='B'

def test_tiny_provider_does_not_call_teacher():
    source=Path('src/llm/trained_provider.py').read_text()+Path('src/llm/tiny_engine.py').read_text()
    assert 'teacher(' not in source and 'ClassicalProvider' not in source and 'make_provider(' not in source

def test_model_selection_ignores_test_accuracy():
    from src.llm.selection import select_validation
    a=dict(seed=42,validation=dict(accuracy=.95,macro_f1=.94),test=dict(accuracy=0))
    b=dict(seed=43,validation=dict(accuracy=.94,macro_f1=.99),test=dict(accuracy=1))
    assert select_validation([a,b]) is a
    with pytest.raises(ValueError):select_validation([dict(seed=42,validation=dict(accuracy=.5,macro_f1=.5))])

def test_checkpoint_mismatch_fails_before_worker_start(tmp_path):
    from src.llm.trained_provider import TinyStoriesProvider
    path=tmp_path/'tampered.pt';path.write_bytes(b'not the selected checkpoint')
    provider=TinyStoriesProvider(path);provider.expected='0'*64
    with pytest.raises(ValueError,match='hash mismatch'):asyncio.run(provider.verify())
    assert provider.process is None and path.read_bytes()==b'not the selected checkpoint'

def test_invalid_worker_action_is_rejected_and_raw_is_preserved(tmp_path):
    import io
    from types import SimpleNamespace
    from src.llm.trained_provider import TinyStoriesProvider
    provider=TinyStoriesProvider(tmp_path/'unused.pt')
    provider.process=SimpleNamespace(poll=lambda:None,stdin=io.StringIO(),
        stdout=io.StringIO('{"label":"X","generation":{"raw_text":"X","token_ids":[3]}}\n'))
    with pytest.raises(ValueError,match='Invalid generated label'):asyncio.run(provider.decide(obs()))
    assert provider.last_generation['raw_text']=='X'

@pytest.mark.parametrize('direction,action',[('LEFT','TURN_LEFT'),('RIGHT','TURN_RIGHT'),('BACK','TURN_AROUND')])
def test_gemma_direction_translation_preserves_model_choice(direction,action):
    from unittest.mock import patch
    from src.llm.advanced import MemoryOllamaProvider
    model_raw=json.dumps(dict(reason='Observable exit selected by the model.',direction=direction))
    provider=MemoryOllamaProvider()
    with patch('src.llm.advanced.api',return_value=dict(done=True,response=model_raw)):
        raw,_=asyncio.run(provider.decide(obs()))
    assert json.loads(raw)['action']==action
    assert provider.last_generation['raw_text']==model_raw

def test_runtime_source_snapshots_are_immutable(tmp_path):
    import zipfile
    from src.telemetry.provenance import snapshot
    (tmp_path/'src').mkdir();source=tmp_path/'src/example.py';source.write_text('first')
    first,manifest=snapshot(tmp_path)
    assert snapshot(tmp_path)[0]==first
    source.write_text('second');second,_=snapshot(tmp_path)
    assert first!=second
    with zipfile.ZipFile(manifest.with_name('source.zip')) as archive:
        assert archive.read('src/example.py')==b'first'
