#!/usr/bin/env python3
"""Recorded odometry bags + NCLT ground truth -> TUM files, ATE, RPE, plot.
Usage: evaluate.py groundtruth.csv RESULTS_DIR"""
import csv, subprocess, sys, tempfile
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from rosbags.highlevel import AnyReader
from rosbags.typesys import Stores, get_typestore
from scipy.spatial.transform import Rotation as R

def pose(xyz, rpy_deg):
    T = np.eye(4)
    T[:3, :3] = R.from_euler('xyz', rpy_deg, degrees=True).as_matrix()
    T[:3, 3] = xyz
    return T

# Sensor poses in the body frame (NCLT paper, Table 4)
EXTRINSIC = {'fastlio': pose([-0.11, -0.18, -0.71], [0, 0, 0]),                  # IMU
             'kiss': pose([0.002, -0.004, -0.957], [0.807, 0.166, -90.703])}     # lidar
TOPIC = {'fastlio': '/Odometry', 'kiss': '/kiss/odometry'}

def save_tum(path, t, poses):
    q = R.from_matrix(poses[:, :3, :3]).as_quat()
    np.savetxt(path, np.column_stack([t, poses[:, :3, 3], q]), fmt='%.9f')

def load_gt(path):
    g = np.loadtxt(path, delimiter=',')
    g = g[np.isfinite(g).all(axis=1)]
    P = np.tile(np.eye(4), (len(g), 1, 1))
    P[:, :3, :3] = R.from_euler('xyz', g[:, 4:7]).as_matrix()
    P[:, :3, 3] = g[:, 1:4]
    return g[:, 0] * 1e-6, P

def load_bag(path, method):
    t, P = [], []
    with AnyReader([path], default_typestore=get_typestore(Stores.ROS2_HUMBLE)) as r:
        conns = [c for c in r.connections if c.topic == TOPIC[method]]
        for conn, _, raw in r.messages(connections=conns):
            m = r.deserialize(raw, conn.msgtype)
            p, q = m.pose.pose.position, m.pose.pose.orientation
            T = np.eye(4)
            T[:3, :3] = R.from_quat([q.x, q.y, q.z, q.w]).as_matrix()
            T[:3, 3] = [p.x, p.y, p.z]
            t.append(m.header.stamp.sec + m.header.stamp.nanosec * 1e-9)
            P.append(T)
    if not P:
        raise SystemExit(f'no {TOPIC[method]} messages in {path}')
    # express the estimate as motion of the body frame, like the ground truth
    return np.array(t), np.array(P) @ np.linalg.inv(EXTRINSIC[method])

def evo(tool, gt, est, *extra):
    p = subprocess.run([tool, 'tum', gt, est, '-a', '--t_max_diff', '0.05', *extra],
                       capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(p.stderr or p.stdout)
    return {l.split()[0]: float(l.split()[1]) for l in p.stdout.splitlines()
            if len(l.split()) == 2 and l.split()[0] in ('rmse', 'mean', 'max')}

def umeyama(src, dst):
    ms, md = src.mean(0), dst.mean(0)
    U, _, Vt = np.linalg.svd((dst - md).T @ (src - ms))
    S = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    Rm = U @ S @ Vt
    return Rm, md - Rm @ ms

def main():
    gt_csv, res = sys.argv[1], Path(sys.argv[2])
    tg, G = load_gt(gt_csv)
    gt_tum = str(res / 'ground_truth.tum')
    save_tum(gt_tum, tg, G)
    rows = []
    plt.figure(figsize=(7, 7))
    for bag in sorted(res.glob('bag_*')):
        name = bag.name[4:]
        t, P = load_bag(bag, 'fastlio' if name.startswith('fastlio') else 'kiss')
        est = str(res / f'{name}.tum')
        save_tum(est, t, P)
        ate = evo('evo_ape', gt_tum, est)
        row = {'run': name, 'poses': len(t), 'ate_rmse_m': ate['rmse'], 'ate_max_m': ate['max']}
        for d in (10, 100):
            try:
                row[f'rpe_{d}m_rmse_m'] = evo('evo_rpe', gt_tum, est, '--delta', str(d),
                                              '--delta_unit', 'm', '--all_pairs')['rmse']
            except SystemExit as e:
                print(f'RPE {d} m not available for {name}: {e}')
        rows.append(row)
        idx = np.clip(np.searchsorted(tg, t), 0, len(tg) - 1)
        ok = np.abs(tg[idx] - t) < 0.05
        Rm, tv = umeyama(P[ok, :3, 3], G[idx[ok], :3, 3])
        xy = P[:, :3, 3] @ Rm.T + tv
        plt.plot(xy[:, 1], xy[:, 0], label=name, lw=1)
        in_run = (tg >= t[0]) & (tg <= t[-1])
    if not rows:
        raise SystemExit('no bag_* folders found')
    plt.plot(G[in_run, 1, 3], G[in_run, 0, 3], 'k--', label='ground truth', lw=1)
    plt.xlabel('East y [m]'); plt.ylabel('North x [m]'); plt.axis('equal'); plt.legend(); plt.grid(alpha=.3)
    plt.savefig(res / 'trajectories.png', dpi=200, bbox_inches='tight')
    length = np.linalg.norm(np.diff(G[in_run, :3, 3], axis=0), axis=1).sum()
    keys = sorted({k for r in rows for k in r}, key=lambda k: (k != 'run', k))
    with open(res / 'summary.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    print(f'ground-truth path length in run window: {length:.0f} m')
    for r in rows:
        print(r)

if __name__ == '__main__':
    main()
