#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PX4_DIR="${PX4_DIR:-$HOME/MazeDroneAI/PX4-Autopilot}"
[[ -d "$PX4_DIR/.git" ]] || { echo 'PX4 missing; run setup_environment.sh.' >&2; exit 1; }
[[ "$(git -C "$PX4_DIR" rev-parse HEAD)" == 6ea3539157ca358c70a515878b77077af7d4611d ]] || { echo 'PX4 version mismatch.' >&2; exit 1; }
command -v gz >/dev/null || { echo 'Gazebo Harmonic missing.' >&2; exit 1; }
if [[ "${HEADLESS:-0}" != 1 && -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
  echo 'WSLg display missing; check WSLg, or explicitly use HEADLESS=1.' >&2; exit 1
fi
PATH="$(dirname "$PX4_DIR")/px4-venv/bin:$PATH"
export PATH
export PX4_GZ_SIM_RENDER_ENGINE=ogre2
exec python3 "$ROOT/scripts/simulation_process.py" start
