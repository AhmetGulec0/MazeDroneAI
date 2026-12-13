#!/usr/bin/env bash
set -uo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
count="${1:-3}"
[[ "$count" =~ ^[1-9][0-9]*$ ]] || exit 1
for ((i=1;i<=count;i++)); do
  echo "Independent real Easy Maze trial $i/$count"
  bash "$ROOT/scripts/demo.sh" easy navigate headless
  code=$?
  printf 'Trial %s exit=%s\n' "$i" "$code"
done
