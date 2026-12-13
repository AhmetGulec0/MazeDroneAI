"""Safety command contracts with real native MAVSDK value types, no UDP/hardware."""
import asyncio,time
from types import SimpleNamespace
import pytest
pytest.importorskip('mavsdk')
from src.phase4.flight import SafeFlight
from src.safety.guard import SafetyConfig

def scenario(fail_hold=False):
    async def run():
        commands=[];events=[]
        scan=SimpleNamespace(received=time.monotonic(),minimum=lambda:1.9)
        f=SafeFlight(SafetyConfig(),lambda:scan,lambda kind,**data:events.append((kind,data)))
        f.armed=True;f.armed_updated=f.updated=f.attitude_updated=time.monotonic()
        f.active=True;f.speed=.02;f.altitude=1.5;f.yaw=90
        class Offboard:
            async def set_velocity_ned(self,value):
                if fail_hold:raise RuntimeError('injected Offboard transport failure')
                assert value.north_m_s==value.east_m_s==value.down_m_s==0
                commands.append('HOLD')
        class Action:
            async def land(self):commands.append('LAND');f.armed=False;f.armed_updated=time.monotonic()
        f.offboard=Offboard();f.action=Action()
        await f.land()
        return commands,events,f.armed
    return asyncio.run(run())

def test_verified_zero_velocity_hold_precedes_native_landing():
    commands,events,armed=scenario()
    assert commands[0]=='HOLD' and commands[-1]=='LAND' and not armed
    assert any(k=='controlled_hold_complete' and v['stable'] for k,v in events)

def test_native_landing_is_attempted_even_when_hold_channel_fails():
    commands,events,armed=scenario(True)
    assert commands==['LAND'] and not armed
    assert any(k=='controlled_hold_error' for k,v in events)
