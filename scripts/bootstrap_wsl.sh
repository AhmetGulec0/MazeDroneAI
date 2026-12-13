#!/usr/bin/env bash
# Initial privileged setup in the dedicated Ubuntu distribution only.
set -Eeuo pipefail
trap 'echo "Bootstrap failed at line $LINENO" >&2' ERR
[[ $(id -u) == 0 ]] || { echo 'Run with wsl -d Ubuntu-24.04 -u root -- bash <script>'; exit 1; }
ROOT=/mnt/c/ProjeX/MazeDroneAI
WORK=/home/mazedrone/MazeDroneAI
PX="$WORK/PX4-Autopilot"
# shellcheck disable=SC1091
source /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 ]] || exit 1
id mazedrone >/dev/null 2>&1 || useradd -m -s /bin/bash mazedrone
mkdir -p "$WORK" "$ROOT/logs" "$ROOT/results"
if [[ -f "$ROOT/config/gazebo-apt.preferences" ]]; then
  install -m 644 "$ROOT/config/gazebo-apt.preferences" /etc/apt/preferences.d/mazedrone-gazebo
fi
apt-get update -qq
apt-get install -y git curl sudo python3-venv
if [[ ! -e "$PX" ]]; then
  chown mazedrone:mazedrone "$WORK"
  runuser -u mazedrone -- git clone --branch v1.16.0 --depth 1 https://github.com/PX4/PX4-Autopilot.git "$PX"
fi
[[ $(runuser -u mazedrone -- git -C "$PX" rev-parse HEAD) == 6ea3539157ca358c70a515878b77077af7d4611d ]] || exit 1
python3 -m venv "$WORK/px4-venv"
export PIP_CONSTRAINT="$ROOT/config/requirements-px4.lock"
export VIRTUAL_ENV="$WORK/px4-venv"
export PATH="$VIRTUAL_ENV/bin:$PATH"
if [[ ! -f "$WORK/.px4-v1.16.0-setup" ]]; then
  bash "$PX/Tools/setup/ubuntu.sh" --no-nuttx
  touch "$WORK/.px4-v1.16.0-setup"
fi
unset PIP_CONSTRAINT
chown -R mazedrone:mazedrone "$WORK/px4-venv"
runuser -u mazedrone -- git -C "$PX" submodule update --init --recursive --depth 1 Tools/simulation/gz
runuser -u mazedrone -- python3 -m venv "$WORK/.venv"
runuser -u mazedrone -- "$WORK/.venv/bin/python" -m pip install -r "$ROOT/config/requirements-linux.lock"
"$WORK/.venv/bin/python" -m pip freeze > "$ROOT/results/python-lock.txt"
"$WORK/px4-venv/bin/python" -m pip freeze > "$ROOT/results/px4-python-lock.txt"
dpkg-query -W > "$ROOT/results/ubuntu-packages.lock"
runuser -u mazedrone -- git -C "$PX" submodule status --recursive > "$ROOT/results/px4-submodules.lock"
gz sim --versions > "$ROOT/results/gazebo-version.txt"
echo BOOTSTRAP_COMPLETE
