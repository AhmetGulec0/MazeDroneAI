"""Contract tests with an explicit fake SDK; not live telemetry evidence."""
import asyncio
import sys
import types
from unittest.mock import patch
import pytest
from scripts import check_telemetry


def test_real_hardware_guard_rejects_windows():
    with patch.object(check_telemetry.sys, 'platform', 'win32'):
        with pytest.raises(RuntimeError, match='Ubuntu'):
            check_telemetry.require_sitl()


@pytest.mark.parametrize('discover', [True, False])
def test_native_sdk_binding_is_loopback_and_read_only(monkeypatch, discover):
    connections = []
    class Configuration:
        @staticmethod
        def create_with_component_type(component):
            return component
    class SDK:
        def __init__(self, configuration):
            pass
        async def add_any_connection(self, address):
            connections.append(address)
        async def first_autopilot(self, timeout):
            return object() if discover else None
    class Telemetry:
        def __init__(self, system):
            pass
        async def subscribe_position(self):
            yield types.SimpleNamespace(latitude_deg=1, longitude_deg=2,
                                        relative_altitude_m=3, absolute_altitude_m=4)
    fake_sdk = types.SimpleNamespace(Mavsdk=SDK, Configuration=Configuration,
                                    ComponentType=types.SimpleNamespace(GROUND_STATION=1))
    monkeypatch.setitem(sys.modules, 'mavsdk.asyncio', fake_sdk)
    monkeypatch.setitem(sys.modules, 'mavsdk.asyncio.plugins.telemetry', types.SimpleNamespace(TelemetryAsync=Telemetry))
    monkeypatch.setattr(check_telemetry, 'require_sitl', lambda: None)
    if discover:
        result = asyncio.run(check_telemetry.collect(1))
        assert result['relative_altitude_m'] == 3
    else:
        with pytest.raises(RuntimeError, match='No local SITL'):
            asyncio.run(check_telemetry.collect(1))
    assert connections == ['udpin://127.0.0.1:14540']
