"""Linux-only foreground supervisor. Stop only the recorded private process group."""
import fcntl
import json
import os
import pty
import signal
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "logs/simulation.json"


def identity(pid):
    text = Path(f"/proc/{pid}/stat").read_text()
    return text[text.rfind(")") + 2:].split()[19]  # field 22: process start time


def stop():
    if not STATE.exists():
        print("No project simulation recorded.")
        return
    data = json.loads(STATE.read_text())
    try:
        if identity(data["pid"]) != data["start"] or os.getpgid(data["pid"]) != data["pid"]:
            raise RuntimeError("Process identity differs; refusing to stop it")
        os.killpg(data["pid"], signal.SIGTERM)
    except FileNotFoundError:
        print("Recorded process has already exited.")


def start():
    ROOT.joinpath("logs").mkdir(exist_ok=True)
    with ROOT.joinpath("logs/simulation.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Project simulation is already running") from None
        px4 = Path(os.environ["PX4_DIR"])
        master, slave = pty.openpty()
        with ROOT.joinpath("logs/simulation.log").open("a") as log:
            child = subprocess.Popen(["bash", str(ROOT / "scripts/simulation_bundle.sh")],
                                     cwd=px4, start_new_session=True, stdin=slave, stdout=log, stderr=subprocess.STDOUT)
            os.close(slave)
            data = {"pid": child.pid, "start": identity(child.pid), "px4": str(px4)}
            STATE.write_text(json.dumps(data))
            def terminate(*_):
                try:
                    os.killpg(child.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
            signal.signal(signal.SIGTERM, terminate)
            signal.signal(signal.SIGINT, terminate)
            print(f"Simulation PID {child.pid}; output: {log.name}", flush=True)
            try:
                code = child.wait()
            finally:
                terminate()
                os.close(master)
                STATE.unlink(missing_ok=True)
            return code

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("start", "stop"):
        raise SystemExit("Usage: simulation_process.py start|stop")
    raise SystemExit(start() if sys.argv[1] == "start" else stop())
