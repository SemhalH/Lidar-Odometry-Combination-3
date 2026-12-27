#!/usr/bin/env python3
"""NCLT velodyne_hits.bin + ms25.csv -> ROS 2 bag (/velodyne_points, /imu/data).
Usage: nclt2rosbag.py DATA_DIR OUT_BAG [--max-seconds N]"""
import argparse, struct
from pathlib import Path
import numpy as np
from rosbags.rosbag2 import Writer
from rosbags.typesys import Stores, get_typestore

TS = get_typestore(Stores.ROS2_HUMBLE)
T = TS.types
Header, Time = T['std_msgs/msg/Header'], T['builtin_interfaces/msg/Time']
Cloud, Field = T['sensor_msgs/msg/PointCloud2'], T['sensor_msgs/msg/PointField']
Imu, V3, Quat = T['sensor_msgs/msg/Imu'], T['geometry_msgs/msg/Vector3'], T['geometry_msgs/msg/Quaternion']
MAGIC = struct.pack('<4H', *[44444] * 4)
RAW = np.dtype([('x', '<u2'), ('y', '<u2'), ('z', '<u2'), ('i', 'u1'), ('l', 'u1')])
OUT = np.dtype([('x', '<f4'), ('y', '<f4'), ('z', '<f4'), ('intensity', '<f4'), ('time', '<f4'), ('ring', '<u2')])
FIELDS = [Field(name=n, offset=OUT.fields[n][1], datatype=d, count=1)
          for n, d in [('x', 7), ('y', 7), ('z', 7), ('intensity', 7), ('time', 7), ('ring', 4)]]
SCAN_US = 100_000  # one scan = 100 ms of packets (10 Hz spin rate)

def header(utime, frame):
    return Header(stamp=Time(sec=int(utime // 1_000_000), nanosec=int(utime % 1_000_000) * 1000), frame_id=frame)

def packets(path):
    with open(path, 'rb') as f:
        while True:
            h = f.read(24)
            if len(h) < 24:
                return
            if h[:8] != MAGIC:
                raise ValueError(f'bad packet magic at byte {f.tell() - 24}')
            n, utime = struct.unpack('<IQ', h[8:20])
            body = f.read(n * 8)
            if len(body) < n * 8:
                return
            yield utime, np.frombuffer(body, RAW)

def scans(path):
    start, parts = None, []
    for utime, p in packets(path):
        if start is None:
            start = utime
        if utime - start >= SCAN_US and parts:
            yield start, utime, np.concatenate(parts)
            start, parts = utime, []
        out = np.empty(len(p), OUT)
        for k in ('x', 'y', 'z'):
            out[k] = p[k] * 0.005 - 100.0
        out['intensity'], out['ring'] = p['i'], p['l']
        out['time'] = utime - start  # microseconds from scan start
        parts.append(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('data', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--max-seconds', type=float, help='convert only the first N seconds (quick test)')
    a = ap.parse_args()

    imu = np.loadtxt(a.data / 'ms25.csv', delimiter=',')
    imu = imu[np.isfinite(imu).all(axis=1)]
    zero = np.zeros(9)
    k = n_scans = 0
    t0 = None
    with Writer(a.out, version=8) as w:
        ci = w.add_connection('/imu/data', Imu.__msgtype__, typestore=TS)
        cl = w.add_connection('/velodyne_points', Cloud.__msgtype__, typestore=TS)

        def write(conn, utime, msg):
            w.write(conn, int(utime) * 1000, TS.serialize_cdr(msg, conn.msgtype))

        for start, end, pts in scans(a.data / 'velodyne_hits.bin'):
            t0 = start if t0 is None else t0
            if a.max_seconds and start - t0 > a.max_seconds * 1e6:
                break
            while k < len(imu) and imu[k, 0] <= end:  # IMU first, in time order
                r = imu[k]
                write(ci, r[0], Imu(
                    header=header(int(r[0]), 'imu'),
                    orientation=Quat(x=0.0, y=0.0, z=0.0, w=1.0),
                    orientation_covariance=np.array([-1.0] + [0.0] * 8),
                    angular_velocity=V3(x=r[7], y=r[8], z=r[9]), angular_velocity_covariance=zero,
                    linear_acceleration=V3(x=r[4], y=r[5], z=r[6]), linear_acceleration_covariance=zero))
                k += 1
            # bag time = scan end (when a driver would publish); header stamp = scan start
            write(cl, end, Cloud(
                header=header(start, 'velodyne'), height=1, width=len(pts), fields=FIELDS, is_bigendian=False,
                point_step=OUT.itemsize, row_step=OUT.itemsize * len(pts),
                data=np.frombuffer(pts.tobytes(), np.uint8), is_dense=True))
            n_scans += 1
    print(f'wrote {n_scans} scans and {k} IMU messages to {a.out}')

if __name__ == '__main__':
    main()
