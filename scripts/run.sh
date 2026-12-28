#!/usr/bin/env bash
# Usage: run.sh fastlio|kiss|kiss_nodeskew BAG [rate]
set -eo pipefail
set -m
set -m
METHOD=$1; BAG=$(realpath "$2"); RATE=${3:-1.0}
ROOT=$(cd "$(dirname "$0")/.." && pwd); OUT=$ROOT/results
mkdir -p "$OUT"
[ -e "$OUT/bag_$METHOD" ] && { echo "Remove $OUT/bag_$METHOD first"; exit 1; }
source "${WS:-$HOME/lo_ws}/install/setup.bash"
case $METHOD in
  fastlio)
    TOPIC=/Odometry
    ros2 launch fast_lio mapping_rviz.launch.py config_path:="$ROOT/config" \
         config_file:=fastlio_nclt.yaml use_sim_time:=true rviz_cfg:="$ROOT/config/fastlio.rviz" < /dev/null > "$OUT/$METHOD.log" 2>&1 & ;;
  kiss|kiss_nodeskew)
    TOPIC=/kiss/odometry
    CFG=$ROOT/config/kiss_nclt.yaml
    [ "$METHOD" = kiss_nodeskew ] && CFG=$ROOT/config/kiss_nclt_nodeskew.yaml
    ros2 launch kiss_icp odometry.launch.py topic:=/velodyne_points config_file:="$CFG" \
         < /dev/null > "$OUT/$METHOD.log" 2>&1 & ;;
  *) echo "unknown method $METHOD"; exit 1 ;;
esac
LAUNCH=$!
ros2 bag record -o "$OUT/bag_$METHOD" $TOPIC < /dev/null > "$OUT/record_$METHOD.log" 2>&1 &
REC=$!
trap 'kill -INT $REC $LAUNCH 2>/dev/null || true' EXIT
sleep 8
ros2 bag play "$BAG" --clock --rate "$RATE"
sleep 10
kill -INT $REC $LAUNCH
wait || true
echo "Done. Log: $OUT/$METHOD.log"
