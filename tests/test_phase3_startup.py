"""Linux flight-control units. Actual startup flight evidence is reported separately."""
import asyncio
from types import SimpleNamespace
import pytest
pytest.importorskip('fcntl')
from src.navigation.phase3 import MemoryMission
from src.safety.guard import SafetyViolation

def mission(north,east):
    m=MemoryMission.__new__(MemoryMission)
    m.recorder=SimpleNamespace(event=lambda *args,**kwargs:None)
    m.flight=SimpleNamespace(north=north,east=east,yaw=90,target=(north,east,1.5,90))
    m.launch_reference=(0,.1);m.launch_reference_verified=False
    return m

def test_startup_uses_observed_pre_takeoff_anchor_not_drifted_pose():
    m=mission(.1,.95)
    async def execute(action):
        assert action=='HOVER' and m.flight.target==(0,.1,1.5,90)
        m.flight.north,m.flight.east=0,.1
    m.flight.execute=execute
    asyncio.run(m.ready_for_navigation())
    assert m.launch_reference_verified

def test_excess_startup_drift_aborts_before_recovery_motion():
    m=mission(2,.1)
    async def execute(action):raise AssertionError('Must abort before motion')
    m.flight.execute=execute
    with pytest.raises(SafetyViolation,match='1.25 m'):asyncio.run(m.ready_for_navigation())
    assert not m.launch_reference_verified

def test_takeoff_anchor_is_actual_onboard_position():
    m=mission(.07,-.12)
    m.prepare_takeoff()
    assert m.launch_reference==(.07,-.12)
