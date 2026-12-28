# Problem log

| Symptom or risk | Diagnosis | Fix |
| --- | --- | --- |
| No path in RViz | `velodyne.yaml` sets `path_en: false` | Set to true |
| Wrong sensor settings at launch | Launch file defaults to `ouster128.yaml` | Pass the NCLT config explicitly |
| Build needs a Livox package | `fast_lio` depends on `livox_ros_driver2` | Build Livox-SDK2 and the driver first |
| No usable per-point time | `velodyne_sync` is already motion-compensated | Convert `velodyne_hits.bin` |
| pip could not find evo 1.38.3 | Not available for Python 3.10 | Pinned evo 1.38.0 |
| One failed package aborted the other builds | Livox `build.sh` builds the whole workspace | `COLCON_IGNORE` in deps; build packages separately |
| kiss_icp: CMake 3.24 required | Sophus needs newer CMake than 3.22.1 | CMake 3.x in a virtual environment |
| Nothing recorded | Background recorder stopped waiting for keyboard input | Redirect its input from `/dev/null` |
| No point cloud in RViz | RViz file subscribes to `/Laser_map` | Changed to `/cloud_registered` |

Unsolved: KISS-ICP produced poses for only about 64% of scans at both playback rates (FAST-LIO2: 87.9%).
Halving the rate did not change this; transport or recording loss was not tested.
