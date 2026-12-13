"""Phase4 SITL estimator profile. Restore prior parameter files on normal shutdown.
Worlds, range and collision geometry are unchanged. No navigation information here.
"""
import fcntl,hashlib,json,math,os,shutil,signal,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    maze=sys.argv[1]
    if maze not in ('easy','medium','hard'):raise ValueError('Unknown maze')
    lock=(ROOT/'logs/phase4-profile.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    px4=Path.home()/'MazeDroneAI/PX4-Autopilot';fs=px4/'build/px4_sitl_default/rootfs'
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
    backup=ROOT/'results/phase4/estimator-profiles'/stamp;backup.mkdir(parents=True)
    saved={}
    for name in ('parameters.bson','parameters_backup.bson'):
        p=fs/name
        if p.exists():shutil.copy2(p,backup/name);saved[name]=hashlib.sha256(p.read_bytes()).hexdigest()
    # This calibrated SITL gyro has 0.0008727 rad/s white noise, no modeled
    # switch-on bias. The hardware default 0.1 rad/s prior allowed false ~0.082
    # rad/s bias learning during GPS bootstrap. Retain online learning, use a
    # simulator-specific switch-on uncertainty; all original files are restored.
    params={'EKF2_GBIAS_INIT':0.001}
    manifest=dict(version='phase4-sim-calibrated-gyro-prior-v4',maze=maze,parameters=params,prior_sha256=saved,restored=False)
    (backup/'profile.json').write_text(json.dumps(manifest,indent=2))
    env={**os.environ,'HEADLESS':'1',**{'PX4_PARAM_'+k:str(v) for k,v in params.items()}}
    child=subprocess.Popen(['bash',str(ROOT/'scripts/start_maze.sh'),maze],cwd=ROOT,env=env)
    def stop(*_):
        subprocess.run(['bash',str(ROOT/'scripts/stop_simulation.sh')],cwd=ROOT,check=False)
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    try:return child.wait()
    finally:
        from cleanup_phase4_gazebo import cleanup
        manifest['server_cleanup']=cleanup()
        for name in saved:shutil.copy2(backup/name,fs/name)
        manifest['restored']=True
        manifest['restored_sha256']={name:hashlib.sha256((fs/name).read_bytes()).hexdigest() for name in saved}
        (backup/'profile.json').write_text(json.dumps(manifest,indent=2))
        lock.close()
if __name__=='__main__':raise SystemExit(main())
