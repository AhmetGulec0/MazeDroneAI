#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
touch "$ROOT/logs/mission.stop"
echo 'Safe hold/landing requested. Keep simulation running until disarmed.'
