"""Wait for the actual project binary instead of assuming a fixed boot delay."""
import sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.check_telemetry import require_sitl
deadline=time.monotonic()+45
while time.monotonic()<deadline:
    try:require_sitl();break
    except RuntimeError:time.sleep(.25)
else:raise RuntimeError('Project PX4 SITL did not start within 45 seconds; inspect simulation log')
