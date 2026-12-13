#!/usr/bin/env bash
set -Eeuo pipefail
trap 'echo "Setup failed at line $LINENO; no success claim. Review output." >&2' ERR
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck disable=SC1091
source /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 ]] || { echo 'Ubuntu 24.04 required.' >&2; exit 1; }
[[ "$(id -u)" != 0 ]] || { echo 'Run as your regular Linux user; sudo is used for packages.' >&2; exit 1; }
WORK="${MAZEDRONE_WORKSPACE:-$HOME/MazeDroneAI}"
[[ "$WORK" != /mnt/* ]] || { echo 'Linux filesystem workspace required, not /mnt.' >&2; exit 1; }
mkdir -p "$WORK" "$ROOT/results"
PX4_DIR="${PX4_DIR:-$WORK/PX4-Autopilot}"
sudo -v
if [[ -f "$ROOT/config/gazebo-apt.preferences" ]]; then
  sudo install -m 644 "$ROOT/config/gazebo-apt.preferences" /etc/apt/preferences.d/mazedrone-gazebo
fi
sudo apt-get update
sudo apt-get install -y git python3-venv python3-pip build-essential cmake ninja-build curl unzip pkg-config
if [[ ! -e "$PX4_DIR" ]]; then
  git clone --branch v1.16.0 --depth 1 https://github.com/PX4/PX4-Autopilot.git "$PX4_DIR"
fi
[[ "$(git -C "$PX4_DIR" rev-parse HEAD)" == 6ea3539157ca358c70a515878b77077af7d4611d ]] || { echo 'Existing PX4 version differs; left untouched.' >&2; exit 1; }
[[ -z "$(git -C "$PX4_DIR" status --porcelain --untracked-files=no)" ]] || { echo 'PX4 has modifications; review them first.' >&2; exit 1; }
git -C "$PX4_DIR" submodule update --init --recursive --depth 1 Tools/simulation/gz
if [[ ! -f "$WORK/.px4-v1.16.0-setup" ]] || ! command -v gz >/dev/null; then
  python3 -m venv "$WORK/px4-venv"
  # shellcheck disable=SC1091
  (export PIP_CONSTRAINT="$ROOT/config/requirements-px4.lock"; source "$WORK/px4-venv/bin/activate"; bash "$PX4_DIR/Tools/setup/ubuntu.sh" --no-nuttx)
  touch "$WORK/.px4-v1.16.0-setup"
fi
gz sim --versions | tee "$ROOT/results/gazebo-version.txt"
[[ "$(gz sim --versions)" == *8.* ]] || { echo 'Harmonic gz-sim 8 is required.' >&2; exit 1; }
python3 -m venv "$WORK/.venv"
"$WORK/.venv/bin/python" -m pip install -r "$ROOT/config/requirements-linux.lock"
"$WORK/.venv/bin/python" -m pip freeze > "$ROOT/results/python-lock.txt"
dpkg-query -W > "$ROOT/results/ubuntu-packages.lock"
git -C "$PX4_DIR" submodule status --recursive > "$ROOT/results/px4-submodules.lock"
echo 'Setup complete. Runtime simulation and sensor checks are still required.'
