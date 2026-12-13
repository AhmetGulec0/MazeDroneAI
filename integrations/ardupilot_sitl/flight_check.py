"""One short, loopback-only Iris acceptance flight using ArduCopter SITL."""

import asyncio
import contextlib
from datetime import datetime, timezone
import math
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import xml.etree.ElementTree as ET

from mavsdk.asyncio import ComponentType, Configuration, Mavsdk
from mavsdk.asyncio.plugins.action import ActionAsync
from mavsdk.asyncio.plugins.modes import ModesAsync
from mavsdk.asyncio.plugins.param import ParamAsync
from mavsdk.asyncio.plugins.telemetry import TelemetryAsync
from mavsdk.autopilot import Autopilot


ROOT = Path.home() / "MazeDroneAI-ArduPilot"
WORLD_NAME = "iris_runway"
MODEL_NAME = "iris_with_gimbal"
MAVLINK_PORT = 14560
FDM_PORT = 9002
ALTITUDE_M = 3.0
SITL_SYSTEM_ID = 71
SIM_RATE_HZ = 1000
SIM_SPEEDUP = 1.0
SCHED_LOOP_RATE = 400
START_LATITUDE = -35.363262
START_LONGITUDE = 149.165237
ANSI_ESCAPE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


def note(message):
    print(message, flush=True)


def read_log(path):
    """Gazebo may insert color escapes between pieces of a single message."""
    return ANSI_ESCAPE.sub("", path.read_text(encoding="utf-8", errors="replace"))


async def wait_for(label, condition, seconds):
    try:
        async with asyncio.timeout(seconds):
            while True:
                result = await condition()
                if result:
                    return result
                await asyncio.sleep(0.25)
    except TimeoutError as error:
        raise RuntimeError(f"Timed out waiting for {label}") from error


def check_child(child, log):
    if child.poll() is not None:
        raise RuntimeError(f"Process exited with {child.returncode}; see {log}")


@contextlib.contextmanager
def launch(command, directory, env, log):
    with log.open("w", encoding="utf-8") as stream:
        child = subprocess.Popen(
            command, cwd=directory, env=env, stdin=subprocess.DEVNULL,
            stdout=stream, stderr=subprocess.STDOUT, start_new_session=True,
        )
        try:
            yield child
        finally:
            if child.poll() is None:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    with contextlib.suppress(ProcessLookupError):
                        os.killpg(child.pid, signal.SIGKILL)
                    child.wait()


async def gazebo_pose(directory, env, label):
    process = await asyncio.create_subprocess_exec(
        "gz", "model", "-m", MODEL_NAME, "-p", env=env,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
    )
    try:
        output, _ = await asyncio.wait_for(process.communicate(), timeout=6)
    except TimeoutError:
        process.kill()
        await process.communicate()
        note(f"Gazebo pose query timed out ({label})")
        return
    (directory / f"pose-{label}.txt").write_bytes(output)


async def flight(system, directory, env):
    action = ActionAsync(system)
    modes = ModesAsync(system)
    telemetry = TelemetryAsync(system)

    async def ready():
        if not await system.is_connected():
            return False
        state = await telemetry.health()
        if not (
            state.is_armable and state.is_global_position_ok and state.is_home_position_ok
            and state.is_gyrometer_calibration_ok and state.is_accelerometer_calibration_ok
        ):
            return False
        if (await telemetry.gps_info()).fix_type < 3:
            return False
        position = await telemetry.position()
        if all(math.isfinite(value) for value in (
            position.latitude_deg, position.longitude_deg, position.relative_altitude_m,
        )):
            return position

    async def mode_is(name):
        mode = await modes.current_mode()
        return mode.name.casefold() == name.casefold()

    async def airborne_near_target():
        position = await telemetry.position()
        if await telemetry.in_air() and abs(position.relative_altitude_m - ALTITUDE_M) <= 0.45:
            return position

    async def landed():
        state = await telemetry.landed_state()
        return state.name == "ON_GROUND"

    async def disarmed():
        return not await telemetry.armed()

    await asyncio.wait_for(telemetry.set_rate_position(5.0), timeout=12)
    await asyncio.wait_for(telemetry.set_rate_gps_info(2.0), timeout=12)
    position = await wait_for("MAVLink GPS/EKF, calibrated IMU and normal pre-arm checks", ready, 100)
    if (
        abs(position.latitude_deg - START_LATITUDE) > 0.01
        or abs(position.longitude_deg - START_LONGITUDE) > 0.01
    ):
        raise RuntimeError("Position does not match the Iris SITL world")
    if await telemetry.armed() or await telemetry.in_air():
        raise RuntimeError("Iris did not start disarmed on the ground")
    note(f"TELEMETRY lat={position.latitude_deg:.7f} lon={position.longitude_deg:.7f}")
    note("READY MAVLink 3D GPS, global/home estimate, IMU calibration and pre-arm checks")
    pose_ground = asyncio.create_task(gazebo_pose(directory, env, "ground"))
    await modes.set_mode("Guided")
    await wait_for("GUIDED mode telemetry", lambda: mode_is("Guided"), 10)
    note("GUIDED confirmed")

    try:
        await action.set_takeoff_altitude(ALTITUDE_M)
        await wait_for("valid flight readiness in GUIDED", ready, 10)
        await action.arm()
        await wait_for("armed telemetry", telemetry.armed, 10)
        note("ARMED confirmed")
        await action.takeoff()
        at_target = await wait_for("airborne near 3 m", airborne_near_target, 25)
        note(f"TAKEOFF relative_altitude_m={at_target.relative_altitude_m:.3f}")

        hover_pose = asyncio.create_task(gazebo_pose(directory, env, "hover"))
        samples = []
        for _ in range(7):
            position = await telemetry.position()
            if not (await telemetry.armed() and await telemetry.in_air()):
                raise RuntimeError("Flight interrupted during hover")
            samples.append(position.relative_altitude_m)
            await asyncio.sleep(0.5)
        if not all(abs(altitude - ALTITUDE_M) <= 0.45 for altitude in samples):
            raise RuntimeError(f"Hover altitude out of tolerance: {samples}")
        note(f"HOVER 7 samples, range={min(samples):.3f}..{max(samples):.3f} m")

        await action.land()
        await wait_for("landed telemetry", landed, 35)
        final = await telemetry.position()
        if not math.isfinite(final.relative_altitude_m) or abs(final.relative_altitude_m) > 0.60:
            raise RuntimeError(f"Landed altitude out of tolerance: {final.relative_altitude_m}")
        note(f"LANDED relative_altitude_m={final.relative_altitude_m:.3f}")
        if await telemetry.armed():
            await action.disarm()
        await wait_for("disarmed telemetry", disarmed, 10)
        note("DISARMED confirmed")
        await asyncio.gather(pose_ground, hover_pose, gazebo_pose(directory, env, "landed"))
    except Exception:
        with contextlib.suppress(Exception):
            if await telemetry.armed():
                if not await landed():
                    await asyncio.wait_for(action.land(), timeout=8)
                    await wait_for("ground after cleanup land", landed, 15)
                if await telemetry.armed():
                    await asyncio.wait_for(action.disarm(), timeout=8)
        raise


async def verify_timing(system):
    params = ParamAsync(system)
    expected = (
        ("SIM_RATE_HZ", SIM_RATE_HZ, params.get_param_int),
        ("SCHED_LOOP_RATE", SCHED_LOOP_RATE, params.get_param_int),
        ("SIM_SPEEDUP", SIM_SPEEDUP, params.get_param_float),
    )
    for name, target, read in expected:
        value = await asyncio.wait_for(read(name), timeout=12)
        note(f"MAVLINK_PARAM {name}={value}")
        if value != target:
            raise RuntimeError(f"{name} read back as {value}, expected {target}")


async def main():
    plugin_dir = ROOT / "ardupilot_gazebo"
    world = plugin_dir / "worlds" / f"{WORLD_NAME}.sdf"
    sitl = ROOT / "arducopter"
    version_file = ROOT / "git-version.txt"
    for required in (world, sitl, version_file, ROOT / "build/libArduPilotPlugin.so"):
        if not required.is_file():
            raise RuntimeError(f"Missing integration asset: {required}")
    if not shutil.which("gz"):
        raise RuntimeError("Gazebo command not found")
    for port in (MAVLINK_PORT, FDM_PORT):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.bind(("127.0.0.1", port))

    run = ROOT / "runs" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    run.mkdir(parents=True)
    note(f"LOG_DIR={run}")
    # Skip camera rendering in the isolated headless world. The upstream Iris,
    # flight dynamics, IMU and NavSat systems are retained.
    world_xml = ET.parse(world)
    world_element = world_xml.getroot().find("world")
    if world_element is None:
        raise RuntimeError(f"No world element in {world}")
    step = world_element.findtext("physics/max_step_size")
    imu_model = plugin_dir / "models" / "iris_with_standoffs" / "model.sdf"
    imu_rate = ET.parse(imu_model).getroot().findtext(".//sensor[@name='imu_sensor']/update_rate")
    if step is None or imu_rate is None:
        raise RuntimeError("Missing Gazebo physics step or Iris IMU rate")
    if float(step) != 1.0 / SIM_RATE_HZ or float(imu_rate) != SIM_RATE_HZ:
        raise RuntimeError(f"Gazebo step {step} s and IMU rate {imu_rate} Hz do not match SITL")
    note(f"GAZEBO_TIMING max_step_size={step} s imu_update_rate={imu_rate} Hz")
    for plugin in world_element.findall("plugin"):
        if plugin.get("filename") == "gz-sim-sensors-system":
            world_element.remove(plugin)
    world = run / world.name
    world_xml.write(world, encoding="utf-8", xml_declaration=True)
    env = {
        **os.environ,
        "GZ_IP": "127.0.0.1",
        "GZ_PARTITION": f"mazedrone-ardupilot-{os.getpid()}",
        "GZ_SIM_SYSTEM_PLUGIN_PATH": str(ROOT / "build"),
        "GZ_SIM_RESOURCE_PATH": f"{plugin_dir / 'models'}:{plugin_dir / 'worlds'}",
    }
    gazebo_log = run / "gazebo.log"
    sitl_log = run / "arducopter.log"
    # Use a fresh working directory for each flight. Enable disarmed logging
    # only on this simulator so its gyro rates are available even on pre-arm failure.
    diagnostic_defaults = run / "diagnostics.parm"
    diagnostic_defaults.write_text("LOG_DISARMED 1\n", encoding="ascii")
    defaults = f"{ROOT / 'copter.parm'},{ROOT / 'gazebo-iris.parm'},{diagnostic_defaults}"
    gcs = Configuration.create_with_component_type(ComponentType.GROUND_STATION)
    async with Mavsdk(gcs) as sdk:
        await sdk.add_any_connection(f"udpin://127.0.0.1:{MAVLINK_PORT}")
        with launch(["stdbuf", "-oL", "-eL", "gz", "sim", "-s", "-r", "-v4", str(world)], run, env, gazebo_log) as gz:
            await asyncio.sleep(2)
            check_child(gz, gazebo_log)
            command = [
                "stdbuf", "-oL", "-eL", str(sitl), "--model", "JSON",
                "--rate", str(SIM_RATE_HZ), "--speedup", str(SIM_SPEEDUP),
                "--sim-address", "127.0.0.1", "--sim-port-out", str(FDM_PORT),
                "--home", f"{START_LATITUDE},{START_LONGITUDE},584,0", "--defaults", defaults,
                "--sysid", str(SITL_SYSTEM_ID),
                "--serial0", f"udpclient:127.0.0.1:{MAVLINK_PORT}",
                "--serial1", "none", "--serial2", "none",
            ]
            with launch(command, run, env, sitl_log) as ap:
                async def plugin_connected():
                    check_child(gz, gazebo_log)
                    check_child(ap, sitl_log)
                    plugin_log = read_log(gazebo_log)
                    sensor_log = read_log(sitl_log)
                    return (
                        "Loaded system [ArduPilotPlugin]" in plugin_log
                        and f"JSON control interface set to 127.0.0.1:{FDM_PORT}" in sensor_log
                        and "JSON received:" in sensor_log
                        and all(field in sensor_log for field in ("imu: gyro", "accel_body", "quaternion"))
                    )

                await wait_for("real Gazebo plugin JSON link", plugin_connected, 30)
                note("GAZEBO_JSON_LINK connected")
                system = await sdk.first_autopilot(timeout_s=30.0)
                if system is None or await system.autopilot_type() != Autopilot.ARDUPILOT:
                    raise RuntimeError("No ArduPilot autopilot heartbeat")
                if await system.get_system_id() != SITL_SYSTEM_ID:
                    raise RuntimeError("Unexpected MAVLink system ID")
                note(f"HEARTBEAT autopilot=ARDUPILOT sysid={SITL_SYSTEM_ID}")
                await verify_timing(system)
                await flight(system, run, env)
    note("PASS")


if __name__ == "__main__":
    asyncio.run(main())
