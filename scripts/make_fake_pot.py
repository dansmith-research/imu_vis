"""Generate a synthetic pot (data/synthetic/fake_pot_F1.csv) in the logger's CSV format.

A main stem 3 deg off vertical, two tillers (24 and 33 deg), 16 + 9 + 7 two-ranked leaves whose
inner angle runs from about 72 deg (bottom) to 28 deg (top), bell-shaped leaf lengths, and a
2.1 deg heading drift accumulating linearly across the pot. Ruler tip = sensor -X; sensor face up.

Usage: python make_fake_pot.py -o fake_pot_F1.csv
"""
import argparse

import numpy as np
import pandas as pd
from scipy.spatial.transform import Rotation as Rot

AX = np.array([-1.0, 0, 0])


def incl(v): return np.degrees(np.arcsin(np.clip(v[2] / np.linalg.norm(v), -1, 1)))
def azim(v): return np.degrees(np.arctan2(v[0], v[1]))
def wrap(a): return (a + 180) % 360 - 180
def angle(a, b): return np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1)))


def frame_from(d, up_hint):
    d = d / np.linalg.norm(d); xs = -d
    z = up_hint - (up_hint @ xs) * xs; z /= np.linalg.norm(z); y = np.cross(z, xs)
    return np.column_stack([xs, y, z])


def dir_from(incl_deg, az_deg):
    i, a = np.radians(incl_deg), np.radians(az_deg)
    return np.array([np.cos(i) * np.sin(a), np.cos(i) * np.cos(a), np.sin(i)])


def tilt_toward(base, inner_deg, az_deg):
    h = dir_from(0, az_deg); h = h - (h @ base) * base; h /= np.linalg.norm(h)
    t = np.radians(inner_deg); return np.cos(t) * base + np.sin(t) * h


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("-o", "--out", default="fake_pot_F1.csv"); ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args(); rng = np.random.default_rng(a.seed)
    t = pd.Timestamp("2026-12-14 15:30:00"); psi0 = 41.0; drift_total = 2.1
    up = np.array([0, 0, 1.0])
    plan = [("origin_start", "", "", dir_from(0, psi0), up, None, None)]
    ms = dir_from(90 - 3.0, psi0 + 120)
    plan.append(("main_stem", "MS", "", ms, dir_from(0, psi0 + 120 + 180), None, None))
    tv = {}
    for k, (lean, az) in {"T1": (24, psi0 + 60), "T2": (33, psi0 - 150)}.items():
        v = dir_from(90 - lean, az); tv[k] = v
        plan.append(("tiller", k, "", v, dir_from(0, az + 180), None, None))

    def leaves(sid, stem, n, phy_az, height):
        w = np.linspace(1.0, 13.0, n); h = np.cumsum(w * (height / w.sum())); out = []
        for r in range(1, n + 1):
            inner = 72 - (72 - 28) * (r - 1) / (n - 1) + rng.normal(0, 3)
            az = phy_az + (0 if r % 2 else 180) + rng.normal(0, 12)
            d = tilt_toward(stem, inner, az)
            L = 12 + 60 * np.exp(-0.5 * ((r - 0.65 * n) / (0.33 * n)) ** 2) + rng.normal(0, 2)
            out.append(("leaf", sid, r, d, up, round(L, 1), round(h[r - 1], 1)))
        return out

    plan += leaves("MS", ms, 16, psi0 + 30, 95)
    plan += leaves("T1", tv["T1"], 9, psi0 + 60 + 90, 55)
    plan += leaves("T2", tv["T2"], 7, psi0 - 150 + 90, 40)
    plan.append(("origin_end", "", "", dir_from(0, psi0), up, None, None))

    rows = []; o_vec = None; stems = {}; N = len(plan)
    for i, (ft, sid, rank, d, uph, L, hgt) in enumerate(plan):
        t += pd.Timedelta(seconds=float(rng.uniform(9, 16)))
        R = Rot.from_matrix(Rot.from_euler("z", drift_total * i / (N - 1), degrees=True).as_matrix() @ frame_from(d, uph))
        yaw, pitch, roll = R.as_euler("ZYX", degrees=True)
        qx, qy, qz, qw = R.as_quat()
        if qw < 0: qx, qy, qz, qw = -qx, -qy, -qz, -qw
        g = R.as_matrix().T @ up + rng.normal(0, 0.002, 3)
        v = R.as_matrix() @ AX
        if ft == "origin_start": o_vec = v
        if ft in ("main_stem", "tiller"): stems[sid] = v
        head = wrap(azim(v) - azim(o_vec)) if ft != "origin_start" else ""
        inner = angle(stems[sid], v) if ft == "leaf" else ""
        rows.append(dict(session_date="2026-12-14", time=t.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3], pot="F1", genotype="Fake genotype A",
                         frame_type=ft, stem_id=sid, leaf_rank=rank, note="SYNTHETIC",
                         incl_from_horizontal_deg=round(incl(v), 2), inner_angle_to_stem_deg=round(inner, 2) if inner != "" else "",
                         heading_vs_origin_deg=round(head, 2) if head != "" else "", roll_deg=round(roll, 3), pitch_deg=round(pitch, 3), yaw_deg=round(yaw, 3),
                         q0=round(qw, 5), q1=round(qx, 5), q2=round(qy, 5), q3=round(qz, 5), quat_source="synthetic",
                         ruler_x=round(v[0], 5), ruler_y=round(v[1], 5), ruler_z=round(v[2], 5), ax_g=round(g[0], 4), ay_g=round(g[1], 4), az_g=round(g[2], 4),
                         angle_sd_deg=round(abs(rng.normal(0.08, 0.03)), 3), gyro_mean_dps=round(abs(rng.normal(0.4, 0.2)), 2), n_samples=20, flag="",
                         leaf_length_cm=L if L else "", insertion_height_cm=hgt if hgt else ""))
    pd.DataFrame(rows).to_csv(a.out, index=False)
    print(f"{len(rows)} synthetic frames -> {a.out}")


if __name__ == "__main__":
    main()
