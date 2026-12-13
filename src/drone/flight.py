"""MAVSDK native 4.4 SITL controller. No Gazebo pose manipulation."""
import asyncio
import math
import time
from scripts.check_telemetry import require_sitl

def yaw_error(a,b):
    return (a-b+180)%360-180

class Flight:
    def __init__(self, config):
        self.config = config
        self.north = self.east = self.altitude = self.yaw = 0.0
        self.updated = self.attitude_updated = 0.0
        self.armed = False
        self.health = False
        self.tasks = []
        self.target = None
        self.active = False
        self.fault = None
        self.guard_callback = None
        self.setpoint_count = 0
        self.landing = False
        self.speed = 0.0

    async def connect(self):
        require_sitl()
        from mavsdk.asyncio import Mavsdk, Configuration, ComponentType
        from mavsdk.asyncio.plugins.telemetry import TelemetryAsync
        from mavsdk.asyncio.plugins.action import ActionAsync
        from mavsdk.asyncio.plugins.offboard import OffboardAsync
        self.sdk = Mavsdk(Configuration.create_with_component_type(ComponentType.GROUND_STATION))
        await self.sdk.add_any_connection('udpin://127.0.0.1:14540')
        self.system = await self.sdk.first_autopilot(20)
        if self.system is None:
            raise RuntimeError('Project SITL not discovered')
        self.telemetry, self.action, self.offboard = TelemetryAsync(self.system),ActionAsync(self.system),OffboardAsync(self.system)
        await self.telemetry.set_rate_position_velocity_ned(20)
        await self.telemetry.set_rate_attitude_euler(20)
        async def positions():
            async for p in self.telemetry.subscribe_position_velocity_ned():
                values=(p.position.north_m,p.position.east_m,-p.position.down_m)
                if not all(math.isfinite(x) for x in values):
                    self.fault='Invalid numeric position telemetry'
                    continue
                self.north,self.east,self.altitude = values
                self.updated = time.monotonic()
                self.speed = math.hypot(p.velocity.north_m_s,p.velocity.east_m_s)
                if self.armed and self.altitude > self.config.max_altitude:
                    self.fault = 'Maximum altitude exceeded'
        async def attitudes():
            async for p in self.telemetry.subscribe_attitude_euler():
                if not math.isfinite(p.yaw_deg):
                    self.fault='Invalid numeric attitude telemetry'
                    continue
                self.yaw = p.yaw_deg
                self.attitude_updated = time.monotonic()
        async def armed():
            async for p in self.telemetry.subscribe_armed():
                self.armed = p
        async def health():
            async for p in self.telemetry.subscribe_health_all_ok():
                self.health = p
        self.tasks = [asyncio.create_task(c()) for c in (positions,attitudes,armed,health)]
        await self.wait(lambda:self.updated>0 and self.attitude_updated>0,60)

    async def wait(self, predicate, timeout, stable=0.0):
        start,good = time.monotonic(),None
        while time.monotonic()-start < timeout:
            if getattr(self,'stop_requested',lambda:False)() and not self.landing:
                self.hold()
                raise RuntimeError('Emergency stop requested')
            if self.fault:
                raise RuntimeError(self.fault)
            if predicate():
                good = time.monotonic() if good is None else good
                if time.monotonic()-good >= stable:
                    return
            else:
                good = None
            await asyncio.sleep(.05)
        raise TimeoutError('Telemetry tolerance not reached')

    def hold(self):
        self.target = (self.north,self.east,self.altitude,self.yaw)

    async def takeoff(self):
        await self.wait(lambda:self.health,45,3)
        await self.action.set_takeoff_altitude(self.config.altitude)
        # PX4 may still be settling initial estimator/pressure checks. Never bypass checks.
        for attempt in range(5):
            try:
                await self.action.arm()
                break
            except Exception:
                if attempt==4:
                    raise
                await asyncio.sleep(3)
        await self.wait(lambda:self.armed,8)
        await self.action.takeoff()
        await self.wait(lambda:abs(self.altitude-self.config.altitude)<.22,35,1)
        self.hold()
        from mavsdk.asyncio.plugins.offboard import PositionNedYaw
        for _ in range(20):
            await self.offboard.set_position_ned(PositionNedYaw(self.north,self.east,-self.config.altitude,self.yaw))
            await asyncio.sleep(.05)
        await self.offboard.start()
        self.target = (self.north,self.east,self.config.altitude,round(self.yaw/90)*90)
        self.active = True
        self.control_task = asyncio.create_task(self.control())

    async def control(self):
        from mavsdk.asyncio.plugins.offboard import VelocityNedYaw
        while self.active:
            try:
                if self.guard_callback:
                    self.guard_callback()
            except Exception as exc:
                self.fault = str(exc)
                self.hold()
            n,e,z,yaw = self.target
            dn,de = n-self.north,e-self.east
            length = math.hypot(dn,de)
            speed = min(self.config.speed, .8*length)
            vn,ve = (speed*dn/length,speed*de/length) if length>.01 else (0,0)
            vd = max(-.35,min(.35,.8*(self.altitude-z)))
            if self.fault:
                vn=ve=vd=0.0
            try:
                await self.offboard.set_velocity_ned(VelocityNedYaw(vn,ve,vd,yaw))
                self.setpoint_count += 1
            except Exception as exc:
                self.fault = 'Setpoint transport failure: '+str(exc)
            await asyncio.sleep(.05)

    async def execute(self, action, step=None):
        if self.fault:
            raise RuntimeError(self.fault)
        n,e,z,yaw = self.target
        if action == 'MOVE_FORWARD':
            r = math.radians(yaw)
            distance = self.config.step if step is None else step
            n += distance*math.cos(r)
            e += distance*math.sin(r)
        elif action in ('TURN_LEFT','TURN_RIGHT','TURN_AROUND'):
            yaw = (yaw+{'TURN_LEFT':-90,'TURN_RIGHT':90,'TURN_AROUND':180}[action])%360
        elif action != 'HOVER':
            raise ValueError('Unknown flight action')
        self.target = (n,e,self.config.altitude,yaw)
        await self.wait(lambda:math.hypot(n-self.north,e-self.east)<.18
                        and abs(yaw_error(self.yaw,yaw))<4
                        and abs(self.altitude-self.config.altitude)<.22,40,.5)

    async def land(self):
        self.landing = True
        self.active = False
        if hasattr(self,'control_task'):
            await self.control_task
        if hasattr(self,'action'):
            await self.action.land()
            # Real disarmed telemetry, never a fixed-duration success claim.
            self.fault = None
            await self.wait(lambda:not self.armed,40,1)

    async def close(self):
        for task in self.tasks:
            task.cancel()
        await asyncio.gather(*self.tasks,return_exceptions=True)
