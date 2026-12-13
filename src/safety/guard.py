"""Deterministic vetoes only: this module never picks routes."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class SafetyConfig:
    altitude: float = 1.5
    max_altitude: float = 2.2
    speed: float = 0.5
    min_wall: float = 0.65
    step: float = 4.0
    timeout: float = 600

    def __post_init__(self):
        values=(self.altitude,self.max_altitude,self.speed,self.min_wall,self.step,self.timeout)
        if not all(math.isfinite(x) for x in values):
            raise ValueError('Safety settings must be finite')
        if not (0<self.altitude<=self.max_altitude<3 and 0<self.speed<=.8
                and self.min_wall>=.65 and 0<self.step<=4 and self.timeout>0):
            raise ValueError('Safety settings exceed simulation envelope')

class SafetyViolation(RuntimeError):
    pass

class SafetyGuard:
    def __init__(self, config):
        self.config = config

    def check(self, scan, sim_now, altitude, telemetry_age, elapsed, stopped=False):
        if not all(math.isfinite(x) for x in (sim_now,altitude,telemetry_age,elapsed)):
            raise SafetyViolation('Invalid numeric telemetry or timestamp')
        if stopped:
            raise SafetyViolation('Emergency stop requested')
        if telemetry_age > 1 or telemetry_age < 0:
            raise SafetyViolation('Telemetry stale or connection lost')
        if altitude > self.config.max_altitude:
            raise SafetyViolation('Maximum altitude exceeded')
        if elapsed > self.config.timeout:
            raise SafetyViolation('Mission timeout')
        if scan is None or not scan.fresh(sim_now):
            raise SafetyViolation('LiDAR stale or unavailable')
        if scan.minimum() is None or scan.minimum() < self.config.min_wall:
            raise SafetyViolation('Minimum wall distance violated')

    def allowed(self, scan):
        actions = ['HOVER']
        if scan.swept_clear(self.config.step):
            actions.append('MOVE_FORWARD')
        # Safe in-place scans do not imply unseen space is clear for translation.
        if scan.minimum() is not None and scan.minimum() > self.config.min_wall:
            actions += ['TURN_LEFT','TURN_RIGHT','TURN_AROUND']
        return tuple(actions)

    def validate(self, action, scan):
        if action not in self.allowed(scan):
            raise SafetyViolation('Unsafe LLM movement rejected: '+action)
