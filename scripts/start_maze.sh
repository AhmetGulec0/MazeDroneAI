#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export MAZE="${1:-easy}"
[[ "$MAZE" == easy || "$MAZE" == medium || "$MAZE" == hard ]] || { echo 'Expected easy|medium|hard' >&2; exit 1; }
exec bash "$ROOT/scripts/start_simulation.sh"
