"""GUIDED movement adapter for the existing V5 mission and safety checks."""

import asyncio
import json
import math
import time

from mavsdk.asyncio import ComponentType, Configuration, Mavsdk
from mavsdk.asyncio.plugins.action import ActionAsync
from mavsdk.asyncio.plugins.mavlink_direct import MavlinkDirectAsync, MavlinkMessage
from mavsdk.asyncio.plugins.modes import ModesAsync
from mavsdk.asyncio.plugins.telemetry import TelemetryAsync
from mavsdk.autopilot import Autopilot

from integrations.ardupilot_sitl.flight_check import MAVLINK_PORT, SITL_SYSTEM_ID, verify_timing
from src.drone.flight import yaw_error
from src.phase4.flight import SafeFlight
from src.safety.guard import SafetyViolation


class GuidedFlight(SafeFlight):
    VERSION = 'arducopter-4.7.3-guided-iris-v5'

    async def connect(self):
        self.sdk = Mavsdk(Configuration.create_with_component_type(ComponentType.GROUND_STATION))
        await self.sdk.add_any_connection(f'udpin://127.0.0.1:{MAVLINK_PORT}')
        self.system = await self.sdk.first_autopilot(35)
        if (self.system is None or await self.system.autopilot_type() != Autopilot.ARDUPILOT
                or await self.system.get_system_id() != SITL_SYSTEM_ID):
            raise RuntimeError('Isolated ArduCopter SITL heartbeat missing')
        self.event('arducopter_heartbeat', system_id=SITL_SYSTEM_ID)
        await verify_timing(self.system)
        self.telemetry = TelemetryAsync(self.system)
        self.action = ActionAsync(self.system)
        self.modes = ModesAsync(self.system)
        self.direct = MavlinkDirectAsync(self.system)
        await self.telemetry.set_rate_position_velocity_ned(30)
        await self.telemetry.set_rate_position(20)
        await self.telemetry.set_rate_attitude_euler(30)
        await self.telemetry.set_rate_gps_info(4)
        self.altitude_updated = 0.0

        async def positions():
            async for sample in self.telemetry.subscribe_position_velocity_ned():
                position, velocity = sample.position, sample.velocity
                values = (position.north_m, position.east_m, velocity.north_m_s, velocity.east_m_s)
                if all(map(math.isfinite, values)):
                    self.north, self.east, vn, ve = values
                    self.speed = math.hypot(vn, ve)
                    self.updated = time.monotonic()
                elif self.armed:
                    self.fault = 'Invalid ArduCopter position telemetry'

        async def home_altitude():
            async for sample in self.telemetry.subscribe_position():
                if math.isfinite(sample.relative_altitude_m):
                    self.altitude = sample.relative_altitude_m
                    self.altitude_updated = time.monotonic()
                elif self.armed:
                    self.fault = 'Invalid home-relative altitude telemetry'

        async def attitudes():
            async for sample in self.telemetry.subscribe_attitude_euler():
                if math.isfinite(sample.yaw_deg):
                    self.yaw = sample.yaw_deg
                    self.attitude_updated = time.monotonic()

        async def armed():
            async for value in self.telemetry.subscribe_armed():
                self.armed = value
                self.armed_updated = time.monotonic()

        async def readiness():
            while True:
                now = time.monotonic()
                health = await self.telemetry.health()
                gps = await self.telemetry.gps_info()
                self.health = (await self.system.is_connected() and gps.fix_type >= 3
                               and health.is_armable and health.is_global_position_ok
                               and health.is_home_position_ok and health.is_gyrometer_calibration_ok
                               and health.is_accelerometer_calibration_ok)
                if now - self.updated <= .5 and now - self.attitude_updated <= .5:
                    self.gate.add(now, self.north, self.east, self.altitude, self.yaw, self.speed)
                await asyncio.sleep(.1)

        self.tasks.extend(asyncio.create_task(task())
                          for task in (positions, home_altitude, attitudes, armed, readiness))
        await self.wait(lambda: min(self.updated, self.attitude_updated, self.altitude_updated) > 0, 110)

    def preflight_check(self):
        if not self.health:
            return False, 'ArduCopter: GPS/EKF, IMU ve pre-arm bekleniyor'
        if time.monotonic() - self.altitude_updated > .5:
            return False, 'ArduCopter: kalkış noktasına göre güncel irtifa bekleniyor'
        good, status = super().preflight_check()
        if getattr(self, 'contact_ready', lambda: True)() is False:
            return False, 'Gazebo duvar temas konuları bekleniyor'
        return good, status

    async def takeoff(self):
        deadline = time.monotonic() + 100
        while time.monotonic() < deadline:
            if self.stop_requested():
                raise SafetyViolation('Safe stop before arming')
            ready, status = self.preflight_check()
            if status != self.last_status:
                self.event('preflight_gate', status=status, passed=ready)
                self.last_status = status
            if ready:
                break
            await asyncio.sleep(.1)
        else:
            raise SafetyViolation(f'ArduCopter pre-arm readiness timed out: {self.last_status}')
        self.launch_reference = (self.north, self.east)
        clearance = self.scan_getter().minimum()
        self.launch_drift_limit = min(.75, clearance - .85 - .25)
        self.preflight_verified = True
        self.event('prearm_verified', position=self.launch_reference, yaw=self.yaw, minimum_m=clearance)
        await self.modes.set_mode('Guided')
        mode = await self.modes.current_mode()
        if mode.name.casefold() != 'guided':
            raise RuntimeError(f'GUIDED telemetry not confirmed: {mode.name}')
        self.event('guided_verified', mode=mode.name)
        await self.action.set_takeoff_altitude(self.config.altitude)
        if not self.preflight_check()[0] or self.stop_requested():
            raise SafetyViolation('Readiness changed before arm')
        self.in_takeoff = True
        await self.action.arm()
        await self.wait(lambda: self.armed, 14)
        self.event('armed_verified')
        await self.action.takeoff()

        def stable_hover():
            self.guard_callback()
            return (math.dist((self.north, self.east), self.launch_reference) < .30
                    and abs(self.altitude - self.config.altitude) < .15
                    and abs(yaw_error(self.yaw, 90)) < 10)

        def climb_complete():
            self.guard_callback()
            return self.altitude >= self.config.altitude - .12

        await self.wait(climb_complete, 38)
        self.target = (*self.launch_reference, self.config.altitude, 90.0)
        self.active = True
        self.control_task = asyncio.create_task(self.control())
        await self.wait(stable_hover, 20, 1.0)
        self.in_takeoff = False
        self.startup_verified = True
        self.event('safe_hover_verified', position=[self.north, self.east], altitude=self.altitude, yaw=self.yaw)

    def motion_check(self):
        if time.monotonic() - self.altitude_updated > 1.0:
            raise SafetyViolation('Home-relative altitude telemetry stale')
        super().motion_check()

    async def velocity(self, vn, ve, vd, yaw):
        # LOCAL_NED velocity + absolute yaw in GUIDED. Position, acceleration
        # and yaw-rate fields are ignored by the 2503 mask.
        payload = dict(time_boot_ms=0, target_system=SITL_SYSTEM_ID, target_component=1,
                       coordinate_frame=1, type_mask=2503, x=0, y=0, z=0,
                       vx=vn, vy=ve, vz=vd, afx=0, afy=0, afz=0,
                       yaw=math.radians(yaw_error(yaw, 0)), yaw_rate=0)
        await self.direct.send_message(MavlinkMessage(
            message_name='SET_POSITION_TARGET_LOCAL_NED', system_id=245, component_id=190,
            target_system_id=SITL_SYSTEM_ID, target_component_id=1, fields_json=json.dumps(payload),
        ))
        self.setpoint_count += 1

    async def control(self):
        while self.active:
            try:
                self.guard_callback()
            except Exception as exc:
                self.fault = str(exc)
                self.hold()
            n, e, z, yaw = self.target
            dn, de = n - self.north, e - self.east
            length = math.hypot(dn, de)
            speed = min(self.config.speed, .8 * length)
            vn, ve = (speed * dn / length, speed * de / length) if length > .01 else (0, 0)
            vd = max(-.35, min(.35, .8 * (self.altitude - z)))
            if self.fault:
                vn = ve = vd = 0.0
            try:
                await self.velocity(vn, ve, vd, yaw)
            except Exception as exc:
                self.fault = 'GUIDED setpoint transport: ' + str(exc)
            await asyncio.sleep(.05)

    async def land(self):
        self.landing = True
        self.active = False
        if hasattr(self, 'control_task'):
            await self.control_task
        try:
            await asyncio.wait_for(self.velocity(0, 0, 0, self.yaw), 3)
        except Exception as exc:
            self.event('controlled_hold_error', error=str(exc))
        await asyncio.wait_for(self.action.land(), 15)
        deadline = time.monotonic() + 48
        while time.monotonic() < deadline:
            if (await self.telemetry.landed_state()).name == 'ON_GROUND' and abs(self.altitude) < .5:
                if await self.telemetry.armed():
                    await self.action.disarm()
                if not await self.telemetry.armed():
                    self.event('landed_disarmed_verified', altitude=self.altitude)
                    return
            await asyncio.sleep(.2)
        raise RuntimeError('ArduCopter touchdown and disarm were not verified')

    async def close(self):
        self.active = False
        await super().close()
        if hasattr(self, 'sdk'):
            await self.sdk.__aexit__(None, None, None)
