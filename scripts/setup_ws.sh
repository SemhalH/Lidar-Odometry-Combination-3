#!/usr/bin/env bash
# Clone pinned versions and build. Usage: ./scripts/setup_ws.sh [workspace]
set -eo pipefail
WS=${1:-$HOME/lo_ws}
source /opt/ros/humble/setup.bash
mkdir -p "$WS/src" "$WS/deps"
touch "$WS/deps/COLCON_IGNORE"
get() { [ -d "$2" ] || git clone "$1" "$2"; git -C "$2" checkout -q "$3"; git -C "$2" submodule update --init --recursive; }
get https://github.com/Livox-SDK/Livox-SDK2 "$WS/deps/Livox-SDK2" c0796f04c143143899c87a773d9f6b7136453c0b
get https://github.com/Livox-SDK/livox_ros_driver2 "$WS/src/livox_ros_driver2" 21445540f0d100dc86a7e6df312dd70bbdb4afdf
get https://github.com/SaxionMechatronics/FAST_LIO_ROS2 "$WS/src/FAST_LIO_ROS2" 60c76192e83c078e5817f57aed05af2e2edfa23d
get https://github.com/PRBonn/kiss-icp "$WS/src/kiss-icp" 1ffa7d7512f10bfc8b1185095011fa31184019e3

cmake -S "$WS/deps/Livox-SDK2" -B "$WS/deps/Livox-SDK2/build"
cmake --build "$WS/deps/Livox-SDK2/build" -j2
sudo cmake --install "$WS/deps/Livox-SDK2/build"
sudo ldconfig

# KISS-ICP's downloaded Sophus needs CMake >= 3.24
python3 -m venv "$HOME/cmake_venv"
"$HOME/cmake_venv/bin/pip" install "cmake>=3.24,<4"

DRV="$WS/src/livox_ros_driver2"
cp -f "$DRV/package_ROS2.xml" "$DRV/package.xml"
mkdir -p "$DRV/launch" && cp -rf "$DRV/launch_ROS2/." "$DRV/launch/"

cd "$WS"
export MAKEFLAGS=-j2
colcon build --packages-select livox_ros_driver2 --cmake-args -DCMAKE_BUILD_TYPE=Release -DROS_EDITION=ROS2 -DHUMBLE_ROS=humble
source install/setup.bash
colcon build --packages-select fast_lio --cmake-args -DCMAKE_BUILD_TYPE=Release
CMAKE_COMMAND="$HOME/cmake_venv/bin/cmake" colcon build --packages-select kiss_icp --cmake-args -DCMAKE_BUILD_TYPE=Release
