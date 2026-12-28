# Lidar odometry replication: FAST-LIO2 and KISS-ICP on NCLT 2013-01-10

Combination 3: KISS-ICP (paper 1) and FAST-LIO2 (paper 4).
Part 3 replicates FAST-LIO2 (sequence "nclt 9", paper ATE 5.56 m). Part 6 runs KISS-ICP on the same data.

## Requirements
Ubuntu 22.04, ROS 2 Humble (desktop), about 40 GB free disk, internet access.
    sudo apt install ros-humble-desktop ros-humble-pcl-ros ros-humble-pcl-conversions cmake build-essential git python3-pip
    pip install -r requirements.txt

## Data (not stored in Git)
From https://robots.engin.umich.edu/nclt/ download session **2013-01-10**: velodyne, sensor data, ground truth. Arrange as
    data/velodyne_hits.bin
    data/ms25.csv
    data/groundtruth_2013-01-10.csv
Use `velodyne_hits.bin`, NOT `velodyne_sync/` (that is already motion-compensated, in the body frame, and at camera rate).

## Run
    ./scripts/setup_ws.sh                                   # clone pinned code and build
    source ~/lo_ws/install/setup.bash
    python3 scripts/nclt2rosbag.py data data/nclt_0110      # convert to a ROS 2 bag
    ./scripts/run.sh fastlio data/nclt_0110                 # Part 3 (RViz opens)
    ./scripts/run.sh kiss data/nclt_0110                    # Part 6
    ./scripts/run.sh kiss_nodeskew data/nclt_0110           # optional parameter study
    python3 scripts/evaluate.py data/groundtruth_2013-01-10.csv results

`evaluate.py` writes TUM files, ATE, RPE (10 m and 100 m), `summary.csv` and `trajectories.png` to `results/`.

## Screen recording
Start the recorder before `run.sh` and keep RViz (fixed frame `camera_init` for FAST-LIO2, `odom_lidar` for KISS-ICP)
and the terminal visible. Show the start, a turn, and the final trajectory for each method.

## Record your environment
    ./scripts/system_info.sh | tee results/system_info.txt

## Notes from the reported runs (Ubuntu 22.04 on WSL2)
Install the Python tools in a virtual environment (used instead of the pip line above):

    python3 -m venv ~/lo_venv && ~/lo_venv/bin/pip install -r requirements.txt

Activate it only for conversion and evaluation: `source ~/lo_venv/bin/activate`.
The second KISS-ICP run used half speed: `./scripts/run.sh kiss data/nclt_0110 0.5`.
Rename each `results/bag_kiss` (to `bag_kiss_rate10`, `bag_kiss_rate05`) before the next run.
