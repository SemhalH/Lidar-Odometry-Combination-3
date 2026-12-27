# Problem log
Items 1-4 were found by inspecting code and data documentation before the first run; confirm each on your machine.
Add every build/run problem you meet: symptom, diagnosis, fix (or attempts, if unsolved).

1. `velodyne.yaml` has `path_en: false`, so RViz shows no path. Set to true in `config/fastlio_nclt.yaml`.
2. FAST-LIO launch files default to `ouster128.yaml`; `run.sh` passes the NCLT config explicitly.
3. `fast_lio` depends on `livox_ros_driver2` even for Velodyne data; `setup_ws.sh` builds it first.
4. NCLT `velodyne_sync` scans are already motion-compensated and lack per-point time; the converter uses `velodyne_hits.bin`.
