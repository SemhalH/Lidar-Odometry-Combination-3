#!/usr/bin/env bash
# Clone the pinned versions and build. Usage: ./scripts/setup_ws.sh [workspace]
set -eo pipefail
WS=${1:-$HOME/lo_ws}
source /opt/ros/humble/setup.bash
mkdir -p "$WS/src" "$WS/deps"
get() { [ -d "$2" ] || git clone "$1" "$2"; git -C "$2" checkout -q "$3"; git -C "$2" submodule update --init --recursive; }
get https://github.com/Livox-SDK/Livox-SDK2 "$WS/deps/Livox-SDK2" c0796f04c143143899c87a773d9f6b7136453c0b
get https://github.com/Livox-SDK/livox_ros_driver2 "$WS/src/livox_ros_driver2" 21445540f0d100dc86a7e6df312dd70bbdb4afdf
get https://github.com/SaxionMechatronics/FAST_LIO_ROS2 "$WS/src/FAST_LIO_ROS2" 60c76192e83c078e5817f57aed05af2e2edfa23d
get https://github.com/PRBonn/kiss-icp "$WS/src/kiss-icp" 1ffa7d7512f10bfc8b1185095011fa31184019e3
# FAST-LIO needs the Livox message package even for a Velodyne
cmake -S "$WS/deps/Livox-SDK2" -B "$WS/deps/Livox-SDK2/build"
cmake --build "$WS/deps/Livox-SDK2/build" -j2
sudo cmake --install "$WS/deps/Livox-SDK2/build"
sudo ldconfig
(cd "$WS/src/livox_ros_driver2" && ./build.sh humble)
cd "$WS"
colcon build --symlink-install --packages-select fast_lio kiss_icp --cmake-args -DCMAKE_BUILD_TYPE=Release
