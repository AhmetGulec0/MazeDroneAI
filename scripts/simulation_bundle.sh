#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ -n "${MAZE:-}" ]]; then
  [[ "$MAZE" == easy || "$MAZE" == medium || "$MAZE" == hard ]] || exit 1
  export PX4_GZ_MODELS="$PX4_DIR/Tools/simulation/gz/models"
  export GZ_SIM_SYSTEM_PLUGIN_PATH="$PX4_DIR/build/px4_sitl_default/src/modules/simulation/gz_plugins:${GZ_SIM_SYSTEM_PLUGIN_PATH:-}"
  export GZ_SIM_RESOURCE_PATH="$ROOT/worlds:$PX4_GZ_MODELS:${GZ_SIM_RESOURCE_PATH:-}"
  export PX4_GZ_WORLD="$MAZE"
  export PX4_GZ_STANDALONE=1
  gz sim -r -s "$ROOT/worlds/$MAZE.sdf" &
  server=$!
  trap 'kill "$server" 2>/dev/null || true' EXIT
  if [[ -z "${HEADLESS:-}" ]]; then gz sim -g & fi
fi
make j=2 px4_sitl gz_x500_lidar_2d
