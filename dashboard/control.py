"""Local typed process orchestration. No route or telemetry injection endpoint."""
import asyncio
import fcntl
import json
import os
import signal
import subprocess
import time
from datetime import datetime,timezone
from pathlib import Path
import httpx
from dashboard.data import ROOT,read
from dashboard import viewer
from src.mazes import ARDUPILOT_MAZES

class ControlError(RuntimeError):pass

def simulation_alive():
    state=read(ROOT/'logs/simulation.json')
    if not state:return False
    try:
        text=Path(f'/proc/{state["pid"]}/stat').read_text();start=text[text.rfind(')')+2:].split()[19]
        return start==state['start']
    except (FileNotFoundError,KeyError,IndexError):return False

class Controller:
    def __init__(self,monitor):
        self.monitor=monitor;self.lock=asyncio.Lock();self.process=None;self.launching=False
        self.maze='easy';self.model='tinystories';self.last_error=None;self.log=None;self.ollama={};self.last_probe=0
        self.autopilot='px4'
        self.operator_file=None
        self.cancel_launch=False;self.probe_task=None;self.reset_at=0
    def busy(self):
        if self.launching or (self.process is not None and self.process.poll() is None):return True
        for name in ('mission.lock','demo.lock'):
            with (ROOT/'logs'/name).open('a') as lock:
                try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:return True
        return False
    async def select(self,maze,model):
        if self.busy():raise ControlError('Uçuş veya hazırlık sırasında model/labirent değiştirilemez.')
        self.maze,self.model=maze,model
        if model!='gemma':await self.release_gemma()
    async def release_gemma(self):
        try:
            async with httpx.AsyncClient(timeout=3) as client:
                await client.post('http://127.0.0.1:11435/api/generate',json={'model':'gemma3:4b','keep_alive':0})
        except Exception:pass
    async def start_sim(self):
        if self.maze in ARDUPILOT_MAZES:
            raise ControlError('V2 labirentleri için ArduPilot ile Başlat seçeneğini kullanın.')
        if self.busy():raise ControlError('Aktif görev var; önce güvenli iniş isteyin.')
        self.autopilot='px4'
        if simulation_alive():
            if self.monitor.get(self.maze)['gazebo_connected']:
                viewer.start(self.maze);return
            raise ControlError('Başka labirent simülasyonu açık; önce simülasyonu kapatın.')
        self.launching=True;self.cancel_launch=False
        try:
            gate=await asyncio.create_subprocess_exec('flock','-w','25',str(ROOT/'logs/phase4-profile.lock'),'true')
            await gate.wait()
            if gate.returncode or self.cancel_launch:raise ControlError('Önceki simülasyon kapanışı tamamlanmadı veya başlatma durduruldu.')
            stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
            log=(ROOT/f'logs/dashboard-sim-{stamp}.log').open('x')
            subprocess.Popen(['python3',str(ROOT/'scripts/start_phase4_simulation.py'),self.maze],cwd=ROOT,env={**os.environ,'HEADLESS':'1'},
                             stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            log.close()
            for _ in range(120):
                if self.cancel_launch:raise ControlError('Başlatma kullanıcı tarafından durduruldu.')
                if self.monitor.get(self.maze)['lidar_connected']:
                    viewer.start(self.maze);return
                await asyncio.sleep(.25)
            raise ControlError('Gazebo/LiDAR başlangıcı doğrulanamadı; süreç logunu kontrol edin.')
        finally:self.launching=False
    async def start_ardupilot(self,timeout,*,hold=False):
        async with self.lock:
            if self.busy() or simulation_alive():
                raise ControlError('Önce açık görev veya PX4 simülasyonunu kapatın.')
            if self.model!='tinystories':
                raise ControlError('ArduPilot görevi için TinyStories modelini seçin.')
            python=Path.home()/'MazeDroneAI/.venv/bin/python'
            if not (Path.home()/'MazeDroneAI-ArduPilot/arducopter').is_file():
                raise ControlError('Doğrulanmış ArduCopter SITL kurulumu bulunamadı.')
            stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
            operator_file=ROOT/f'logs/dashboard-ardupilot-{stamp}.operator'
            operator_file.write_text('hold' if hold else 'run')
            log=(ROOT/f'logs/dashboard-ardupilot-{stamp}.log').open('x')
            try:
                self.process=subprocess.Popen([str(python),str(ROOT/'integrations/ardupilot_sitl/run_maze.py'),
                    '--maze',self.maze,'--timeout',str(timeout),'--operator-file',str(operator_file)],cwd=ROOT,stdin=subprocess.DEVNULL,
                    stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            except Exception:
                log.close()
                raise
            self.log=log
            self.autopilot='ardupilot'
            self.operator_file=operator_file
            self.reset_at=time.time()
            self.last_error=None
    async def bridge(self):
        try:
            async with httpx.AsyncClient(timeout=2) as client:
                response=await client.get('http://127.0.0.1:11435/api/version');response.raise_for_status();return
        except Exception:pass
        log=(ROOT/'logs/dashboard-ollama-bridge.log').open('a')
        subprocess.Popen(['python3',str(ROOT/'scripts/ollama_wsl_bridge.py')],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        log.close();await asyncio.sleep(.5)
    async def start_mission(self,mode='navigate',timeout=900):
        async with self.lock:
            if self.maze in ARDUPILOT_MAZES:
                raise ControlError('V2 labirentleri için ArduPilot ile Başlat seçeneğini kullanın.')
            if self.busy():raise ControlError('Bir görev zaten çalışıyor.')
            if not simulation_alive():await self.start_sim()
            if not self.monitor.get(self.maze)['lidar_connected']:raise ControlError('Seçilen labirentin gerçek LiDAR verisi hazır değil.')
            self.launching=True
            try:
                self.cancel_launch=False
                if self.model=='gemma':await self.bridge()
                if self.cancel_launch:raise ControlError('Görev başlatma durduruldu.')
                stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
                self.log=(ROOT/f'logs/dashboard-mission-{stamp}.log').open('x')
                python=Path.home()/'MazeDroneAI/.venv/bin/python'
                self.process=subprocess.Popen([str(python),str(ROOT/'scripts/run_phase4.py'),'--maze',self.maze,'--model',self.model,
                    '--mode',mode,'--timeout',str(timeout)],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=self.log,stderr=subprocess.STDOUT,start_new_session=True)
                self.last_error=None
            finally:self.launching=False
    async def stop(self):
        if not self.busy():raise ControlError('Durdurulacak aktif görev yok.')
        self.cancel_launch=True
        if self.autopilot=='ardupilot' and self.process and self.process.poll() is None:
            self.process.send_signal(signal.SIGINT)
            return
        (ROOT/'logs/mission.stop').write_text('Dashboard requested controlled hold and landing\n')
    async def close_sim(self):
        if self.busy():raise ControlError('Görev sürüyor. Önce Güvenli Durdur ve iniş doğrulaması gerekir.')
        if self.autopilot=='ardupilot' and not simulation_alive():return
        live=read(ROOT/'logs/phase4-live.json',{})
        if live.get('armed') is True and time.time()-live.get('written_at',0)<3:raise ControlError('Armed telemetrisi var; simülasyon kapatılamaz.')
        python=Path.home()/'MazeDroneAI/.venv/bin/python'
        probe=await asyncio.create_subprocess_exec(str(python),str(ROOT/'scripts/probe_phase4_idle.py'),stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.STDOUT)
        await probe.communicate()
        if probe.returncode:raise ControlError('Gerçek DISARMED doğrulanamadı; simülasyon açık bırakıldı.')
        p=await asyncio.create_subprocess_exec('bash',str(ROOT/'scripts/stop_simulation.sh'),stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.STDOUT)
        await p.communicate()
        cleanup=await asyncio.create_subprocess_exec('python3',str(ROOT/'scripts/cleanup_phase4_gazebo.py'),stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.STDOUT)
        await cleanup.communicate()
        viewer.stop()
        await self.release_gemma()
    async def reset(self):
        if self.busy():raise ControlError('Aktif görev sıfırlanamaz.')
        self.last_error=None;self.reset_at=time.time()
    async def probe_models(self):
        if time.monotonic()-self.last_probe<5:return
        self.last_probe=time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                tags=(await client.get('http://127.0.0.1:11435/api/tags')).json()
                loaded=(await client.get('http://127.0.0.1:11435/api/ps')).json()
            self.ollama=dict(connected=True,available=any(m['name']=='gemma3:4b' for m in tags['models']),loaded=loaded.get('models',[]))
        except Exception:self.ollama=dict(connected=False,available=False,loaded=[])
    async def snapshot(self):
        if (self.probe_task is None or self.probe_task.done()) and time.monotonic()-self.last_probe>=5:
            self.probe_task=asyncio.create_task(self.probe_models())
        ardu=self.autopilot=='ardupilot'
        live_path=ROOT/('logs/ardupilot-live.json' if ardu else 'logs/phase4-live.json')
        incoming=read(live_path,{})
        if self.busy() and (self.process is None or self.process.poll() is not None) and time.time()-incoming.get('written_at',0)<1.5:
            self.maze=incoming.get('maze',self.maze)
            if incoming.get('model') in ('gemma','tinystories','classical'):self.model=incoming['model']
        monitor={'scan':None} if ardu else self.monitor.get(self.maze)
        scan=monitor.pop('scan')
        live=incoming
        fresh=time.time()-live.get('written_at',0)<1.5 and live.get('maze')==self.maze and live.get('written_at',0)>self.reset_at
        running=bool(self.process and self.process.poll() is None) if ardu else simulation_alive()
        if ardu:
            monitor.update(gazebo_connected=fresh and running and bool(live.get('lidar')),
                           lidar_connected=fresh and running and bool(live.get('lidar_fresh')))
        last_mission=None
        if not fresh:
            if live.get('maze')==self.maze and live.get('written_at',0)>self.reset_at:
                last_mission=dict(mission_id=live.get('mission_id'),result=live.get('state'),source='LAST_RECORDED_STATUS_NOT_LIVE')
            live={}
        if self.process and self.process.poll() is not None and self.log:
            self.log.close();self.log=None
        tiny=read(ROOT/'config/phase4/tinystories_active.json') or read(ROOT/'config/tinystories_active.json',{})
        tiny_ready=bool(tiny and (ROOT/tiny['checkpoint']).exists() and (Path.home()/'MazeDroneAI/training-venv/bin/python').exists())
        if self.model=='tinystories':model_ready=tiny_ready
        elif self.model=='classical':model_ready=True
        else:model_ready=self.ollama.get('available',False)
        if scan and not live.get('lidar'):
            live['lidar']=dict(ranges=scan.ranges,kinds=[scan.ray_kind(v) for v in scan.ranges],angle_min=scan.angle_min,
                angle_step=scan.angle_step,range_max=scan.range_max,sim_time=scan.sim_time,evidence=scan.all_evidence())
        return dict(app='MazeDrone AI',server_time=time.time(),mode='LIVE',selected=dict(maze=self.maze,model=self.model),busy=self.busy(),
            autopilot=self.autopilot,simulation_running=running,connections=dict(gazebo=monitor['gazebo_connected'],lidar=monitor['lidar_connected'],
                px4=bool(not ardu and fresh and live.get('telemetry_fresh')),
                ardupilot=bool(ardu and running and fresh and live.get('telemetry_fresh')),llm=model_ready),ollama=self.ollama,tiny_ready=tiny_ready,
            live=live,last_mission=last_mission,visual_pose=monitor.get('pose'),viewer=viewer.status(),monitor_error=monitor.get('error'),error=self.last_error)
