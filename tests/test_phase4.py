import math
import time
import pytest
from src.phase4.flight import StabilityGate
from src.phase4.perception import EvidenceScan

def test_stability_gate_rejects_finite_but_impossible_pose():
    gate=StabilityGate()
    for i in range(60):gate.add(i*.1,425,1635,0,90,86)
    assert not gate.check(5.9)[0]

def test_stability_gate_requires_full_fresh_stationary_window():
    gate=StabilityGate()
    for i in range(60):gate.add(i*.1,.02,.03,0,90.1,.02)
    assert gate.check(5.9)[0]

def test_stationary_east_alignment_uses_runtime_cardinal_tolerance():
    gate=StabilityGate()
    for i in range(60):gate.add(i*.1,.01,.02,0,79,.01)
    assert gate.check(5.9)[0]
    other=StabilityGate()
    for i in range(60):other.add(i*.1,.01,.02,0,0,.01)
    assert not other.check(5.9)[0]
    assert not gate.check(8)[0]

def test_stability_gate_rejects_recent_drift():
    gate=StabilityGate()
    for i in range(60):gate.add(i*.1,i*.006,0,0,90,.1)
    assert not gate.check(5.9)[0]

def scan(value):return EvidenceScan((value,)*1080,-math.radians(135),math.radians(270)/1079,.1,30,1,time.monotonic())

@pytest.mark.parametrize('value',[math.nan,-math.inf,-1,0,30,31])
def test_unknown_or_invalid_never_certifies_motion(value):
    s=scan(value)
    assert s.sector(0) is None and not s.swept_clear(4)

def test_censored_no_hit_is_typed_lower_bound_not_unknown_or_infinite_free_space():
    s=scan(math.inf)
    assert s.evidence(0)['kind']=='RANGE_LIMIT'
    assert s.evidence(0)['lower_bound_m']==30
    assert s.swept_clear(4) and not s.swept_clear(30)
    assert s.evidence(180)['kind']=='OUTSIDE_FOV' and s.sector(180) is None

def test_finite_obstacle_still_vetoes_censored_corridor():
    s=scan(math.inf);values=list(s.ranges);values[540]=3;s.ranges=tuple(values)
    assert not s.swept_clear(4)

def test_windows_reader_rename_failure_is_deferred_and_next_sample_recovers(tmp_path,monkeypatch):
    import os,json
    from src.phase4.runtime import atomic_json
    path=tmp_path/'live.json';assert atomic_json(path,{'sequence':1})
    replace=os.replace
    def held(*args):raise PermissionError('Windows reader holds destination')
    monkeypatch.setattr(os,'replace',held)
    assert atomic_json(path,{'sequence':2},defer_permission=True) is False
    assert json.loads(path.read_text())['sequence']==1
    monkeypatch.setattr(os,'replace',replace)
    assert atomic_json(path,{'sequence':3},defer_permission=True)
    assert json.loads(path.read_text())['sequence']==3

def test_v4_protocol_ignores_history_and_loop_correlations():
    from src.phase4.protocol import serialize
    a=dict(e='1101',v='1102',p='B',a='FLRBH',s='110?',h='R',c=1,d=0)
    b={**a,'h':'F','c':0,'d':1,'s':'???1','full_map':'never serialized','goal':[24,16]}
    assert serialize(a)==serialize(b)=='e1101 v1102 pB aFLRBH ='

def test_invalid_velocity_in_flight_is_not_treated_as_zero():
    from src.phase4.flight import SafeFlight
    from src.safety.guard import SafetyConfig,SafetyViolation
    flight=SafeFlight(SafetyConfig(),lambda:None,lambda *a,**k:None)
    flight.speed=float('nan')
    with pytest.raises(SafetyViolation):flight.motion_check()
