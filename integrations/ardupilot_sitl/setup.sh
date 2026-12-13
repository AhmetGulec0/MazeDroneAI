#!/usr/bin/env bash
set -euo pipefail

# Keep upstream assets and all build outputs on WSL's Linux filesystem.
install_root="$HOME/MazeDroneAI-ArduPilot"
plugin_dir="$install_root/ardupilot_gazebo"
commit=d9c5097c3d8333435712ffed86bca8ce00c4bb46
archive=https://firmware.ardupilot.org/Copter/stable/SITL_x86_64_linux_gnu
params="https://raw.githubusercontent.com/ArduPilot/ardupilot/$commit/Tools/autotest/default_params"
mkdir -p "$install_root"
cd "$install_root"

fetch() {
    curl --fail --silent --show-error --location --connect-timeout 15 --max-time 65 \
        "$1" --output "$2.download"
    mv -- "$2.download" "$2"
}

[[ "$(uname -m)" == x86_64 ]] || { echo 'This SITL build requires Linux x86-64.' >&2; exit 1; }
command -v gz >/dev/null
command -v ninja >/dev/null
export GZ_VERSION=harmonic

if [[ ! -f /usr/include/rapidjson/document.h ]]; then
    mkdir -p rapidjson
    if [[ ! -f rapidjson/usr/include/rapidjson/document.h ]]; then
        cd rapidjson
        timeout 35 apt-get download rapidjson-dev
        archives=(rapidjson-dev_*.deb)
        [[ ${#archives[@]} == 1 ]]
        dpkg-deb -x "${archives[0]}" .
        cd "$install_root"
    fi
    export CPATH="$install_root/rapidjson/usr/include${CPATH:+:$CPATH}"
    export CMAKE_PREFIX_PATH="$install_root/rapidjson/usr${CMAKE_PREFIX_PATH:+:$CMAKE_PREFIX_PATH}"
fi

fetch "$archive/git-version.txt" git-version.txt
grep -qx "commit $commit" git-version.txt || { echo 'Stable firmware commit changed.' >&2; exit 1; }
if [[ ! -f arducopter ]]; then
    fetch "$archive/arducopter" arducopter
fi
chmod u+x arducopter
grep '^APMVERSION:' git-version.txt
fetch "$params/copter.parm" copter.parm
fetch "$params/gazebo-iris.parm" gazebo-iris.parm

if [[ ! -d "$plugin_dir/.git" ]]; then
    timeout 100 git clone --depth 1 https://github.com/ArduPilot/ardupilot_gazebo.git "$plugin_dir"
fi
git -C "$plugin_dir" rev-parse HEAD | tee gazebo-plugin.commit
cmake -S "$plugin_dir" -B "$install_root/build" -G Ninja -DCMAKE_BUILD_TYPE=Release
timeout 180 cmake --build "$install_root/build" --parallel 3 \
    --target ArduPilotPlugin CameraZoomPlugin GstCameraPlugin
