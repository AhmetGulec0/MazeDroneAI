"""Position-stable prearm gate and Offboard ascent; no route or world geometry."""
import asyncio
import math
import time
from collections import deque
from src.drone.flight import Flight,yaw_error
from src.safety.guard import SafetyViolation

class StabilityGate:
    def __init__(self,seconds=5):self.seconds=seconds;self.samples=deque(maxlen=160)
    def add(self,t,n,e,z,yaw,speed):self.samples.append((t,n,e,z,yaw,speed))
    def check(self,now):
        recent=[r for r in self.samples if now-r[0]<=self.seconds+.3]
        if len(recent)<40 or recent[-1][0]-recent[0][0]<self.seconds-.3:return False,'Kararlı örnek penceresi bekleniyor'
        if now-recent[-1][0]>.5:return False,'Telemetri güncel değil'
        last=recent[-1]
        if not all(math.isfinite(v) for r in recent for v in r):return False,'Geçersiz sayısal telemetri'
        if any(math.hypot(r[1],r[2])>.4 or abs(r[3])>.3 or r[5]>.15 for r in recent):return False,'Yerel başlangıç kestirimi kararlı değil'
        if any(max(r[i] for r in recent)-min(r[i] for r in recent)>.16 for i in (1,2)):return False,'Başlangıç konumu sürükleniyor'
        if max(abs(yaw_error(r[4],last[4])) for r in recent)>2.5:return False,'Başlangıç yönü sürükleniyor'
        if abs(yaw_error(last[4],90))>18:return False,'Başlangıç doğu yönü kestirimi henüz oturmadı'
        return True,'Konum ve yön kararlı'

class SafeFlight(Flight):
    VERSION='phase4-prearm-stability-reseeded-offboard-ascent-v4'
    def __init__(self,config,scan_getter,event):
        super().__init__(config)
        self.scan_getter=scan_getter;self.event=event;self.gate=StabilityGate()
        self.armed_updated=0;self.health_updated=0;self.launch_reference=None
        self.preflight_verified=False;self.startup_verified=False;self.in_takeoff=False
        self.last_status=None
        self.launch_drift_limit=.45

    async def connect(self):
        # Existing native MAVSDK 4.4 connection and telemetry; no dependency replacement.
        await super().connect()
        async def stamps():
            while True:
                if self.updated and self.attitude_updated:
                    self.gate.add(time.monotonic(),self.north,self.east,self.altitude,self.yaw,self.speed)
                await asyncio.sleep(.1)
        async def armed_stamp():
            async for value in self.telemetry.subscribe_armed():
                self.armed=value;self.armed_updated=time.monotonic()
        self.tasks.extend([asyncio.create_task(stamps()),asyncio.create_task(armed_stamp())])

    def preflight_check(self):
        now=time.monotonic();scan=self.scan_getter()
        if self.fault:return False,self.fault
        if not self.health:return False,'PX4 sağlık kontrolleri bekleniyor'
        if now-self.updated>.5 or now-self.attitude_updated>.5:return False,'Telemetri bağlantısı güncel değil'
        if scan is None or now-scan.received>.5:return False,'LiDAR bekleniyor'
        if scan.minimum() is None or scan.minimum()<1.5:return False,'Başlangıç güvenlik mesafesi yetersiz'
        return self.gate.check(now)

    async def takeoff(self):
        started=time.monotonic()
        while time.monotonic()-started<90:
            if self.stop_requested():raise SafetyViolation('Safe stop before arming')
            good,status=self.preflight_check()
            if status!=self.last_status:self.event('preflight_gate',status=status,passed=good);self.last_status=status
            if good:break
            await asyncio.sleep(.1)
        else:raise SafetyViolation('Prearm stability gate timed out; aircraft was not armed')
        self.launch_reference=(self.north,self.east)
        self.launch_drift_limit=min(.75,self.scan_getter().minimum()-.85-.25)
        self.preflight_verified=True
        yaw=round(self.yaw/90)*90
        self.event('prearm_verified',position=self.launch_reference,yaw=self.yaw,minimum_m=self.scan_getter().minimum(),horizontal_drift_limit_m=self.launch_drift_limit)
        from mavsdk.asyncio.plugins.offboard import PositionNedYaw
        for _ in range(20):
            if not self.preflight_check()[0]:raise SafetyViolation('Prearm stability changed during Offboard preparation')
            await self.offboard.set_position_ned(PositionNedYaw(*self.launch_reference,-max(0,self.altitude),yaw))
            await asyncio.sleep(.05)
        self.in_takeoff=True
        await self.action.arm()
        await self.wait(lambda:self.armed,8)
        # Native MAVSDK can lose its cached pre-arm setpoint on the arm/mode
        # transition. Seed AFTER verified arm, as in the documented sequence.
        for attempt in range(2):
            for _ in range(5):
                if self.stop_requested():raise SafetyViolation('Safe stop during Offboard preparation')
                self.guard_callback();self.motion_check()
                await self.offboard.set_position_ned(PositionNedYaw(*self.launch_reference,-max(0,self.altitude),yaw))
                await asyncio.sleep(.05)
            try:await self.offboard.start();break
            except Exception as exc:
                if attempt or 'NO_SETPOINT_SET' not in str(exc):raise
                self.event('offboard_start_retry',error=str(exc),attempt=attempt+1)
        self.target=(*self.launch_reference,self.config.altitude,yaw)
        self.active=True
        self.control_task=asyncio.create_task(self.control())
        self.event('offboard_ascent_started',anchor=self.launch_reference,altitude_target_m=self.config.altitude)
        await self.wait(lambda:math.hypot(self.north-self.launch_reference[0],self.east-self.launch_reference[1])<.15
                        and abs(self.altitude-self.config.altitude)<.15 and abs(yaw_error(self.yaw,yaw))<4,45,2)
        self.in_takeoff=False;self.startup_verified=True
        self.event('safe_hover_verified',position=[self.north,self.east],altitude=self.altitude,yaw=self.yaw)

    async def control(self):
        # During ascent PX4's position loop owns the horizontal anchor. Vertical
        # position ramps at 0.35 m/s. Navigation still uses bounded velocity control.
        from mavsdk.asyncio.plugins.offboard import PositionNedYaw,VelocityNedYaw
        commanded=max(0,self.altitude);last=time.monotonic()
        while self.active and self.in_takeoff:
            try:
                if self.guard_callback:self.guard_callback()
            except Exception as exc:self.fault=str(exc);self.hold()
            now=time.monotonic();commanded=min(self.config.altitude,commanded+.35*(now-last));last=now
            if self.fault:await self.offboard.set_velocity_ned(VelocityNedYaw(0,0,0,self.yaw))
            else:await self.offboard.set_position_ned(PositionNedYaw(*self.launch_reference,-commanded,self.target[3]))
            self.setpoint_count+=1;await asyncio.sleep(.05)
        if self.active:await super().control()

    def motion_check(self):
        if not math.isfinite(self.speed) or self.speed>1.2:raise SafetyViolation('Implausible or excessive velocity estimate')
        if self.in_takeoff and self.launch_reference and math.dist((self.north,self.east),self.launch_reference)>self.launch_drift_limit:
            raise SafetyViolation(f'Takeoff horizontal drift exceeded clearance-derived {self.launch_drift_limit:.2f} m bound')

    async def land(self):
        self.landing=True
        try:await self._controlled_hold()
        except Exception as exc:
            self.event('controlled_hold_error',status='Bekleme kanalı hata verdi; native iniş yine isteniyor',error=str(exc))
        finally:
            if self.armed:await super().land()

    async def _controlled_hold(self):
        if self.armed and self.active:
            self.hold();self.active=False
            if hasattr(self,'control_task'):await self.control_task
            from mavsdk.asyncio.plugins.offboard import VelocityNedYaw
            self.event('controlled_hold_started',status='İniş öncesi kontrollü bekleme komutu',
                       speed_m_s=self.speed if math.isfinite(self.speed) else None)
            start=time.monotonic();stable=None;verified=False
            while time.monotonic()-start<3:
                scan=self.scan_getter();now=time.monotonic()
                if now-self.updated>.5 or now-self.attitude_updated>.5 or scan is None or now-scan.received>.5:break
                minimum=scan.minimum()
                if minimum is None or minimum<self.config.min_wall or self.altitude>self.config.max_altitude:break
                await self.offboard.set_velocity_ned(VelocityNedYaw(0,0,0,self.yaw));self.setpoint_count+=1
                if math.isfinite(self.speed) and self.speed<.12:
                    stable=now if stable is None else stable
                    if now-stable>=.4:verified=True;break
                else:stable=None
                await asyncio.sleep(.05)
            self.event('controlled_hold_complete',status='Kontrollü bekleme doğrulandı; iniş isteniyor' if verified else 'Bekleme sınırı tamamlandı; güvenli iniş isteniyor',
                       stable=verified,hold_s=time.monotonic()-start,speed_m_s=self.speed if math.isfinite(self.speed) else None)
