"""Owned, read-only Gazebo GUI for the desktop demo; never starts a physics server."""
import fcntl,json,os,re,signal,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STATE=ROOT/'logs/dashboard-viewer.json'

def identity(pid):
    text=Path(f'/proc/{pid}/stat').read_text()
    return text[text.rfind(')')+2:].split()[19]

def status():
    try:
        row=json.loads(STATE.read_text())
        stat=Path(f'/proc/{row["pid"]}/stat').read_text()
        row['running']=stat[stat.rfind(')')+2:].split()[0]!='Z' and identity(row['pid'])==row['start'] and os.getpgid(row['pid'])==row['pid']
        return row
    except (OSError,ValueError,KeyError):return dict(running=False)

def start(maze):
    if maze not in ('easy','medium','hard'):raise ValueError('Unknown maze')
    with (ROOT/'logs/dashboard-viewer.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        previous=status()
        if previous['running']:return previous
        if os.environ.get('MAZEDRONE_DASHBOARD_HEADLESS')=='1':return dict(running=False,reason='Explicit headless demo')
        if not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):return dict(running=False,reason='WSLg display unavailable')
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
        config=json.loads((ROOT/f'config/mazes/{maze}.json').read_text())
        xml=(ROOT/'assets/gz_harmonic_gui.config').read_text()
        xml=re.sub(r'<camera_pose>.*?</camera_pose>','<camera_pose>'+' '.join(map(str,config['cameras']['perspective']))+'</camera_pose>',xml)
        xml=xml.replace('show_again="true"','show_again="false"').replace('<dialog_on_exit>true</dialog_on_exit>','<dialog_on_exit>false</dialog_on_exit>').replace('<start_paused>true</start_paused>','<start_paused>false</start_paused>')
        settings=ROOT/f'logs/dashboard-viewer-{stamp}.config';settings.write_text(xml)
        models=Path.home()/'MazeDroneAI/PX4-Autopilot/Tools/simulation/gz/models'
        env={**os.environ,'GZ_SIM_RESOURCE_PATH':f'{ROOT}/worlds:{models}:'+os.environ.get('GZ_SIM_RESOURCE_PATH','')}
        log=ROOT/f'logs/dashboard-viewer-{stamp}.log'
        with log.open('x') as stream:
            child=subprocess.Popen(['gz','sim','-g','--gui-config',str(settings)],cwd=ROOT,env=env,
                stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
        row=dict(pid=child.pid,start=identity(child.pid),maze=maze,log=str(log),config=str(settings),running=True,
            source='REAL_GAZEBO_GUI_ONLY_NO_PHYSICS_OR_NAVIGATION_CONTROL')
        STATE.write_text(json.dumps(row,indent=2));return row

def stop():
    with (ROOT/'logs/dashboard-viewer.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        row=status()
        if row['running']:
            try:os.killpg(row['pid'],signal.SIGTERM)
            except ProcessLookupError:pass

if __name__=='__main__':
    if sys.argv[1]=='start':print(json.dumps(start(sys.argv[2])))
    elif sys.argv[1]=='stop':stop()
    elif sys.argv[1]=='status':print(json.dumps(status()))
    else:raise SystemExit('start <maze> | stop | status')
