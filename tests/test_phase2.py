import asyncio
import json
import math
import time
from dataclasses import asdict
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from src.sensors.lidar import Scan
from src.safety.guard import SafetyConfig,SafetyGuard,SafetyViolation
from src.llm.navigation import NavigationObservation,DecisionValidator,PromptBuilder,OllamaProvider
from src.drone.flight import yaw_error
from src.telemetry.recorder import Recorder
from scripts.validate_mazes import validate

def scan(value=10):
    return Scan((value,)*1081,-math.radians(135),math.radians(270)/1080,.1,30,1,time.monotonic())

def observation():
    return NavigationObservation(scan().sectors(),90,(0,0),('MOVE_FORWARD','HOVER'),(),(),{})

def test_sector_orientation_and_unknown_back():
    s=scan()
    data=list(s.ranges)
    data[540]=2
    data[900]=3
    data[180]=4
    s.ranges=tuple(data)
    assert s.sectors()==dict(front_m=2,left_m=3,right_m=4,back_m=None)

@pytest.mark.parametrize('v',[math.inf,-math.inf,math.nan,-1,0,31])
def test_invalid_scan_cannot_authorize_motion(v):
    s=scan(v)
    assert s.sector(0) is None
    assert not s.swept_clear(4)

def test_swept_envelope_rejects_offset_obstacle():
    s=scan()
    values=list(s.ranges)
    values[570]=3
    s.ranges=tuple(values)
    assert not s.swept_clear(4)

@pytest.mark.parametrize('field,value',[('altitude',2.3),('telemetry_age',2),('elapsed',601),('stopped',True)])
def test_guard_enforces_limits(field,value):
    args=dict(scan=scan(),sim_now=1,altitude=1.5,telemetry_age=.1,elapsed=1,stopped=False)
    args[field]=value
    with pytest.raises(SafetyViolation):
        SafetyGuard(SafetyConfig()).check(**args)

def test_guard_rejects_old_and_blocked_scan():
    g=SafetyGuard(SafetyConfig())
    with pytest.raises(SafetyViolation):
        g.check(scan(),3,1.5,.1,1)
    with pytest.raises(SafetyViolation):
        g.validate('MOVE_FORWARD',scan(.6))

@pytest.mark.parametrize('altitude,age',[(math.nan,.1),(1.5,math.inf)])
def test_invalid_numeric_telemetry_rejected(altitude,age):
    with pytest.raises(SafetyViolation):
        SafetyGuard(SafetyConfig()).check(scan(),1,altitude,age,1)

@pytest.mark.parametrize('action',['LAND','DELETE','TURN_LEFT'])
def test_invalid_and_not_allowed_llm_decisions(action):
    with pytest.raises(ValueError):
        DecisionValidator().validate(json.dumps(dict(action=action,reason='x')),observation())

def test_prompt_does_not_receive_global_map():
    text=PromptBuilder().build(observation())
    assert 'cells' not in asdict(observation())
    assert 'goal_world' not in text and 'wall_coordinates' not in text
    assert DecisionValidator().validate('{"action":"MOVE_FORWARD","reason":"clear"}',observation()).action=='MOVE_FORWARD'

def test_provider_failure_propagates_without_fabricated_decision():
    with patch('src.llm.navigation.api',side_effect=ConnectionError('offline')):
        with pytest.raises(ConnectionError):
            asyncio.run(OllamaProvider().decide(observation()))

def test_yaw_wraparound():
    assert yaw_error(-179,179)==2

@pytest.mark.parametrize('settings',[dict(speed=2),dict(max_altitude=4),dict(min_wall=.2),dict(timeout=math.nan)])
def test_unsafe_configuration_rejected(settings):
    with pytest.raises(ValueError):
        SafetyConfig(**settings)

@pytest.mark.parametrize('name',['easy','medium','hard'])
def test_worlds_geometry_and_solvability(name):
    r=validate(name,native=False)
    assert r['solvable']
    if name!='easy':
        assert r['cycles']>0 and r['junctions']>0

def test_real_result_writer_distinguishes_unknown_contacts(tmp_path):
    r=Recorder(tmp_path,'easy','test',source='UNIT_TEST')
    r.latencies=[.2,.8,1]
    summary=r.finish('FAILED',SimpleNamespace(contact_messages=0,collision_events=0),error='test only')
    assert summary['collision_events'] is None
    assert summary['llm_p95_s']==1
    assert json.loads((r.path/'summary.json').read_text())['result']=='FAILED'
    events=[json.loads(x) for x in (r.path/'events.jsonl').read_text().splitlines()]
    assert events[-1]['kind']=='mission_result'
