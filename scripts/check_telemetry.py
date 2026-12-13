"""Read-only MAVSDK probe restricted to the project's local PX4 SITL process."""
import argparse
import asyncio
import json
import os
import sys
from pathlib import Path


def require_sitl():
    if sys.platform != "linux":
        raise RuntimeError("Run inside the Ubuntu simulation distribution")
    expected = (Path(os.environ.get("PX4_DIR", str(Path.home() / "MazeDroneAI/PX4-Autopilot"))) / "build/px4_sitl_default/bin/px4").resolve()
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            if (proc / "exe").resolve(strict=True) == expected:
                return
        except (OSError, RuntimeError):
            pass
    raise RuntimeError("Project PX4 SITL binary is not running; refusing any connection")


async def collect(timeout):
    require_sitl()
    from mavsdk.asyncio import Mavsdk, Configuration, ComponentType
    from mavsdk.asyncio.plugins.telemetry import TelemetryAsync
    async def read():
        sdk = Mavsdk(Configuration.create_with_component_type(ComponentType.GROUND_STATION))
        await sdk.add_any_connection("udpin://127.0.0.1:14540")
        drone = await sdk.first_autopilot(timeout)
        if drone is None:
            raise RuntimeError("No local SITL autopilot discovered")
        telemetry = TelemetryAsync(drone)
        async for position in telemetry.subscribe_position():
            return {"latitude_deg": position.latitude_deg, "longitude_deg": position.longitude_deg,
                    "relative_altitude_m": position.relative_altitude_m,
                    "absolute_altitude_m": position.absolute_altitude_m}
    return await asyncio.wait_for(read(), timeout)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeout", type=float, default=30)
    p.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "results/telemetry.json")
    args = p.parse_args()
    result = {"flight_commands_sent": False, "endpoint": "udpin://127.0.0.1:14540"}
    try:
        result.update(status="PASS", position=asyncio.run(collect(args.timeout)))
        code = 0
    except Exception as exc:
        result.update(status="FAIL", error=f"{type(exc).__name__}: {exc}")
        code = 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return code

if __name__ == "__main__":
    raise SystemExit(main())
