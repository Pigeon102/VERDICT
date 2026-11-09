"""Check the visual-odometry path of verdict.geometry.zone_map against the GPS printed on the dashcam overlay.

    python scripts/eval_trajectory.py --geo results/kaggle_geo_maps/out --clips-dir data/subset_for_test/videos \
        --telemetry results/telemetry/subset_for_test --out results/zone_geometry/trajectory_report.md

The path length equals the overlay speed integral by construction (each step is scaled by it), so the test is its shape:
the VO camera centres and the GPS fixes over the same frames are aligned by a 2D rotation + translation (Procrustes,
no scale) and the RMSE of the residuals is reported, with the heading change of both. GPS fixes have about 1 m
resolution; only clips with >= 4 GPS fixes and >= 20 m of GPS track are scored.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from render_zone_video import GeoClip, ego_s, load_speed  # noqa: E402


def gps_xy(rows):
    """Local metric x (east), y (north) of GPS fixes."""
    lat0, lon0 = rows[0][1], rows[0][2]
    k = 111320.0
    return np.array([[(lo - lon0) * k * math.cos(math.radians(lat0)), (la - lat0) * k] for _, la, lo in rows])


def procrustes2d(A: np.ndarray, B: np.ndarray) -> float:
    """RMSE after the best rotation + translation of A onto B (no scale)."""
    a, b = A - A.mean(0), B - B.mean(0)
    U, _, Vt = np.linalg.svd(a.T @ b)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        U[:, -1] *= -1
        R = U @ Vt
    return float(np.sqrt(((a @ R - b) ** 2).sum(1).mean()))


def heading_change(P: np.ndarray) -> float:
    d = P[-1] - P[-2] if len(P) > 1 else np.zeros(2)
    d0 = P[1] - P[0] if len(P) > 1 else np.zeros(2)
    a = math.degrees(math.atan2(d[1], d[0]) - math.atan2(d0[1], d0[0]))
    return (a + 180) % 360 - 180


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--geo", required=True)
    ap.add_argument("--clips-dir", required=True)
    ap.add_argument("--telemetry", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    labels = {int(k): v for k, v in json.loads((Path(args.geo) / "labels.json").read_text(encoding="utf-8")).items()}
    lines = ["# Visual odometry vs overlay GPS", "",
             "Procrustes RMSE (rotation + translation, no scale) between the VO camera path and the GPS fixes at the same "
             "frames. Heading change = angle between the first and last step of each path.", "",
             "| Clip | GPS fixes | GPS track (m) | VO path (m) | RMSE (m) | Heading change GPS / VO (deg) | Steps with VO rotation |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    errs = []
    for npz in sorted((Path(args.geo) / "geo").glob("*.npz")):
        clip = npz.stem
        tel = Path(args.telemetry) / f"{clip}.csv"
        if not tel.exists():
            continue
        video = Path(args.clips_dir) / clip / "video.mp4"
        cap = cv2.VideoCapture(str(video))
        fps, n = cap.get(cv2.CAP_PROP_FPS) or 30.0, int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        spd = load_speed(Path(args.telemetry), clip)
        geo = GeoClip(npz, labels, video, ego_s(spd, n, fps, 8.0), fps)
        rows, seen = [], set()
        for r in csv.DictReader(tel.open(encoding="utf-8")):
            if r["lat"] and r["lon"] and (r["lat"], r["lon"]) not in seen:
                seen.add((r["lat"], r["lon"]))
                rows.append((int(r["frame"]), float(r["lat"]), float(r["lon"])))
        if len(rows) < 4:
            lines.append(f"| {clip} | {len(rows)} | - | {geo.traj.s[-1]:.1f} | - | - | {int((geo.traj.inliers > 0).sum())}/{len(geo.traj.s) - 1} |")
            continue
        G = gps_xy(rows)
        V = np.array([[np.interp(f, geo.frames, geo.traj.C[:, 0]), np.interp(f, geo.frames, geo.traj.C[:, 2])] for f, _, _ in rows])
        glen = float(np.linalg.norm(np.diff(G, axis=0), axis=1).sum())
        rmse = procrustes2d(V, G) if glen >= 20 else None
        if rmse is not None:
            errs.append(rmse)
        lines.append(f"| {clip} | {len(rows)} | {glen:.1f} | {geo.traj.s[-1]:.1f} | {'-' if rmse is None else f'{rmse:.1f}'} | "
                     f"{heading_change(G):+.0f} / {heading_change(V):+.0f} | {int((geo.traj.inliers > 0).sum())}/{len(geo.traj.s) - 1} |")
        print(lines[-1], flush=True)
    if errs:
        lines[3:3] = [f"**Median RMSE {np.median(errs):.1f} m over {len(errs)} clips (max {max(errs):.1f} m).**", ""]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("->", args.out)


if __name__ == "__main__":
    main()
