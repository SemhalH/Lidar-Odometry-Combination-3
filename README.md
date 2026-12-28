# Lidar odometry replication: FAST-LIO2 and KISS-ICP on NCLT 2013-01-10

Combination 3: KISS-ICP (paper 1) and FAST-LIO2 (paper 4).

## Results (1139 m route)

| Run | ATE RMSE [m] | ATE max [m] | RPE 10 m [m] | RPE 100 m [m] |
| --- | --- | --- | --- | --- |
| FAST-LIO2, rate 1.0 | 0.86 | 2.05 | 0.18 | 1.68 |
| KISS-ICP, rate 0.5 | 1.13 | 2.98 | 0.41 | 1.80 |
| KISS-ICP, rate 1.0 | 10.75 | 43.07 | 0.45 | 2.61 |

The FAST-LIO2 paper reports 5.56 m ATE on this sequence. Recordings:
[video 1](https://www.loom.com/share/2ce66d16fa5f4dc1b9e9ddce582b7a0d),
[video 2](https://www.loom.com/share/c76af8f6aafa43059ba31d2f00e660e5).

## Requirements

Ubuntu 22.04 (tested under WSL2), ROS 2 Humble, about 40 GB free disk.

```bash
sudo apt install ros-humble-desktop ros-humble-pcl-ros ros-humble-pcl-conversions \
     python3-colcon-common-extensions cmake build-essential git python3-pip python3-venv
git clone https://github.com/SemhalH/Lidar-Odometry-Combination-3.git
cd Lidar-Odometry-Combination-3
python3 -m venv ~/lo_venv
~/lo_venv/bin/pip install -r requirements.txt
```

## Data (not stored in Git)

From <https://robots.engin.umich.edu/nclt/> download session **2013-01-10** (Velodyne, sensor data, ground truth) and arrange:

```
data/velodyne_hits.bin
data/ms25.csv
data/groundtruth_2013-01-10.csv
```

Use `velodyne_hits.bin`, not `velodyne_sync/`, which is already motion-compensated.

## Build

```bash
./scripts/setup_ws.sh        # clones pinned versions into ~/lo_ws and builds
```

The script collects the build steps that worked for the reported runs.

## Run

```bash
~/lo_venv/bin/python scripts/nclt2rosbag.py data data/nclt_0110

# move the committed recordings aside before re-running
mkdir -p ~/published_bags && mv results/bag_* ~/published_bags/

./scripts/run.sh fastlio data/nclt_0110
./scripts/run.sh kiss data/nclt_0110 1.0 && mv results/bag_kiss results/bag_kiss_rate10
./scripts/run.sh kiss data/nclt_0110 0.5 && mv results/bag_kiss results/bag_kiss_rate05

source ~/lo_venv/bin/activate
python scripts/evaluate.py data/groundtruth_2013-01-10.csv results
deactivate
```

`evaluate.py` writes TUM files, `summary.csv` and `trajectories.png` to `results/`.
The recorded `.db3` bags are not stored in Git; the estimated trajectories are kept as `results/*.tum`.
`results/kiss.log` is from the rate 0.5 run.

Problems met and their fixes: [docs/troubleshooting.md](docs/troubleshooting.md).
