"""Read-only native PX4 diagnostics; timestamped output preserves prior audits."""
import argparse,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from pyulog import ULog
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--log',type=Path)
args=parser.parse_args()
path=args.log or sorted((Path.home()/'MazeDroneAI/PX4-Autopilot/build/px4_sitl_default/rootfs/log').rglob('*.ulg'))[-1]
topics=['vehicle_attitude','sensor_mag','vehicle_magnetometer','estimator_status','estimator_status_flags',
        'estimator_sensor_bias','sensor_combined','vehicle_angular_velocity']
ulog=ULog(str(path),topics)
result=dict(file=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    parameters={k:v for k,v in ulog.initial_parameters.items() if any(s in k for s in ('DECL','MAG','EKF2_GPS','GBIAS','EKF2_IMU_CTRL'))},topics={})
fields={'timestamp','x','y','z','q[0]','q[1]','q[2]','q[3]','magnetometer_ga[0]','magnetometer_ga[1]',
        'magnetometer_ga[2]','cs_yaw_align','cs_mag_hdg','cs_mag_3d','cs_mag_fault','cs_gnss_yaw',
        'gyro_bias[0]','gyro_bias[1]','gyro_bias[2]','gyro_rad[0]','gyro_rad[1]','gyro_rad[2]','xyz[0]','xyz[1]','xyz[2]'}
for dataset in ulog.data_list:
    values={}
    for key,series in dataset.data.items():
        if key not in fields or not len(series):continue
        finite=[float(v) for v in series if float('-inf')<float(v)<float('inf')]
        values[key]=dict(n=len(series),tail=[float(v) if float('-inf')<float(v)<float('inf') else None for v in series[-3:]],
            mean=sum(finite)/len(finite) if finite else None,min=min(finite) if finite else None,max=max(finite) if finite else None)
    result['topics'][f'{dataset.name}:{dataset.multi_id}']=values
out=ROOT/'results/phase4/estimator';out.mkdir(exist_ok=True)
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
target=out/f'{stamp}_{path.stem}.json';target.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
print(json.dumps(dict(audit=str(target),file=str(path),parameters=result['parameters'],topics=list(result['topics']))))
