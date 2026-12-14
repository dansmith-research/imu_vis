"""Turn an IMU frames CSV from the logger into relative transforms for the procedural model.

For each pot:
  * every frame's orientation comes from its quaternion (q0 = w), sensor to world;
  * heading drift is the change in ruler heading between origin_start and origin_end,
    removed linearly over time (skip with --no-drift);
  * the origin frame is the reference: stems and tillers are expressed relative to it,
    leaves relative to their parent stem or tiller.

Outputs one row per frame with the relative rotation (quaternion and ZYX Euler),
the ruler direction in the origin frame, and the angles used in the protocol.

Usage:
  python frames_to_transforms.py data/synthetic/fake_pot_F1.csv -o transforms.csv
"""
import argparse

import numpy as np
import pandas as pd
from scipy.spatial.transform import Rotation as Rot

RULER = np.array([-1.0, 0.0, 0.0])  # ruler tip along sensor -X (from the 2026-12-14 tests)


def heading(v):
    return np.degrees(np.arctan2(v[0], v[1]))


def wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def angle(a, b):
    return np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1)))


def process_pot(df, drift=True):
    df = df.copy()
    df["t"] = pd.to_datetime(df["time"])
    R = [Rot.from_quat([r.q1, r.q2, r.q3, r.q0]) for r in df.itertuples()]
    o = df.index[df.frame_type == "origin_start"]
    e = df.index[df.frame_type == "origin_end"]
    if len(o) == 0:
        raise ValueError(f"pot {df.pot.iloc[0]}: no origin_start frame")
    io = df.index.get_loc(o[0])
    d_total = 0.0
    if drift and len(e):
        ie = df.index.get_loc(e[0])
        d_total = wrap(heading(R[ie].apply(RULER)) - heading(R[io].apply(RULER)))
        t0, t1 = df.t.iloc[io], df.t.iloc[ie]
        frac = ((df.t - t0) / (t1 - t0)).clip(0, 1).to_numpy()
        R = [Rot.from_euler("z", d_total * f, degrees=True) * r for r, f in zip(R, frac)]
    Ro = R[io]
    stems = {}
    out = []
    for k, r in enumerate(df.itertuples()):
        rel_parent = Ro.inv() * R[k]
        parent = "origin"
        if r.frame_type in ("main_stem", "tiller"):
            stems[r.stem_id] = R[k]
        if r.frame_type == "leaf" and r.stem_id in stems:
            rel_parent = stems[r.stem_id].inv() * R[k]
            parent = r.stem_id
        v_origin = (Ro.inv() * R[k]).apply(RULER)
        q = rel_parent.as_quat()  # x, y, z, w
        yaw, pitch, roll = rel_parent.as_euler("ZYX", degrees=True)
        row = dict(pot=r.pot, genotype=r.genotype, time=r.time, frame_type=r.frame_type,
                   stem_id=r.stem_id, leaf_rank=r.leaf_rank, parent=parent,
                   rel_qw=q[3], rel_qx=q[0], rel_qy=q[1], rel_qz=q[2],
                   rel_yaw_deg=yaw, rel_pitch_deg=pitch, rel_roll_deg=roll,
                   ruler_in_origin_x=v_origin[0], ruler_in_origin_y=v_origin[1], ruler_in_origin_z=v_origin[2],
                   from_vertical_deg=np.degrees(np.arccos(np.clip(R[k].apply(RULER)[2], -1, 1))),
                   heading_vs_origin_deg=wrap(heading(R[k].apply(RULER)) - heading(R[io].apply(RULER))),
                   inner_angle_to_stem_deg=(angle(stems[r.stem_id].apply(RULER), R[k].apply(RULER))
                                            if r.frame_type == "leaf" and r.stem_id in stems else np.nan),
                   drift_removed_deg=d_total, flag=r.flag)
        for c in ("leaf_length_cm", "leaf_width_cm", "insertion_height_cm", "stem_length_cm"):
            if c in df.columns:
                row[c] = getattr(r, c)
        out.append(row)
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("-o", "--out", default="transforms.csv")
    ap.add_argument("--no-drift", action="store_true", help="do not remove heading drift")
    a = ap.parse_args()
    df = pd.read_csv(a.csv, dtype={"pot": str})
    res = pd.concat([process_pot(g, drift=not a.no_drift) for _, g in df.groupby("pot", sort=False)])
    res.to_csv(a.out, index=False, float_format="%.4f")
    print(f"{len(res)} frames from {res.pot.nunique()} pot(s) -> {a.out}")


if __name__ == "__main__":
    main()
