#!/usr/bin/env bash
# These are real Gazebo messages, never substituted fixture data.
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$ROOT/results"
command -v gz >/dev/null || { echo 'Gazebo not installed.' >&2; exit 1; }
gz topic -l | tee "$ROOT/results/gazebo-topics.txt"
TOPIC="$(gz topic -l | awk '/\/scan$/ {print; exit}')"
[[ -n "$TOPIC" ]] || { echo 'No scan topic: LiDAR NOT verified.' >&2; exit 1; }
printf '%s\n' "$TOPIC" > "$ROOT/results/lidar-topic.txt"
timeout 20 gz topic -e -t "$TOPIC" -n 1 > "$ROOT/results/lidar-scan.txt"
[[ -s "$ROOT/results/lidar-scan.txt" ]] || { echo 'No LiDAR message received.' >&2; exit 1; }
STATS="$(gz topic -l | awk '/\/world\/.*\/stats$/ {print; exit}')"
[[ -n "$STATS" ]] || { echo 'No world stats topic.' >&2; exit 1; }
timeout 15 gz topic -e -t "$STATS" -n 2 > "$ROOT/results/world-stats.txt"
python3 - "$ROOT/results" <<'PY'
import pathlib, re, sys
root = pathlib.Path(sys.argv[1])
scan = (root / 'lidar-scan.txt').read_text()
values = re.findall(r'^ranges:\s*(\S+)', scan, re.M)
if not values:
    raise SystemExit('No ranges in real scan; NOT verified')
stats = (root / 'world-stats.txt').read_text()
iterations = [int(x) for x in re.findall(r'^iterations:\s*(\d+)', stats, re.M)]
if len(iterations) < 2 or iterations[-1] <= iterations[0]:
    raise SystemExit('World iterations did not advance; physics NOT verified')
print(f'Received {len(values)} real ranges; physics iterations advanced. Inspect raw FoV and GUI separately.')
PY
