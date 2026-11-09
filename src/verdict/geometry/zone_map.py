"""Place regulatory zones on the road surface and test whether vehicles are inside them (zone mapping, M2 groundwork).

Inputs per clip come from the Kaggle notebook verdict-geo-maps (every STRIDE-th frame): Mapillary Vistas label map,
metric depth and intrinsics (MoGe-2), vehicle tracks (YOLO COCO + ByteTrack). Here:
    1. ego trajectory     ORB + essential matrix on static pixels gives rotation and heading; the metric scale of each
                          step comes from the dashcam overlay speed (telemetry), so s matches the M1 distance axis
    2. road position      every road pixel -> camera point (depth, K) -> world -> (s along the trajectory, lateral)
    3. carriageway        road surface connected to the ego lane, bounded per image row by separators (curb, barrier,
                          guard rail, median island, sidewalk); vehicles and people on the road do not cut it
    4. zone in a frame    carriageway pixels whose s lies in [s_start, s_end): the zone covers every lane of our
                          carriageway, follows the road and stays fixed to it from frame to frame
    5. vehicles           ground point of each box -> (s, lateral); inside when s is in the zone and the point is on
                          the carriageway; speed from the world track, "stopped" below STOP_MPS for STOP_S seconds
    6. direction          the carriageway is cut on the left, in order of trust: one-way sign -> no cut; oncoming
                          vehicles whose ground point lies on our road surface (undivided two-way road) -> half a lane
                          right of the nearest one; a yellow centre line -> at the line; otherwise medians and barriers
                          already bound the surface and nothing is cut
Limits: depth and intrinsics come from a monocular model, so positions are good to a few metres, not centimetres; an
undivided two-way road with no oncoming vehicle and no yellow line in view is not cut.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

ROAD = ("Road", "Lane Marking - General", "Lane Marking - Crosswalk", "Crosswalk - Plain", "Service Lane", "Bike Lane",
        "Manhole", "Catch Basin", "Pothole", "Lane Marking - Stop Line", "Lane Marking (only) - Other",
        "Lane Marking - Other", "Parking", "Rail Track")
SEPARATOR = ("Curb", "Barrier", "Guard Rail", "Fence", "Wall", "Sidewalk", "Traffic Island", "Pedestrian Area",
             "Curb Cut", "Terrain")
OCCLUDER = ("Car", "Truck", "Bus", "Motorcycle", "Bicycle", "Person", "Bicyclist", "Motorcyclist", "Other Rider",
            "Other Vehicle", "On Rails", "Trailer", "Caravan", "Boat", "Wheeled Slow", "Car Mount", "Ego Vehicle")
STATIC = ("Building", "Vegetation", "Pole", "Utility Pole", "Street Light", "Traffic Sign (Front)", "Traffic Sign (Back)",
          "Traffic Sign Frame", "Traffic Light", "Billboard", "Wall", "Fence", "Guard Rail", "Barrier", "Curb", "Bridge",
          "Tunnel", "Lane Marking - General", "Lane Marking - Crosswalk", "Signage", "Banner", "Bench", "Fire Hydrant",
          "Junction Box", "Mailbox", "Phone Booth", "Trash Can", "Bike Rack", "Mountain", "Terrain", "Sidewalk")
EGO = ("Ego Vehicle", "Car Mount")
STOP_MPS, STOP_S = 1.0, 2.0


def ids(labels: Dict[int, str], names: Sequence[str]) -> np.ndarray:
    want = {n.lower() for n in names}
    return np.array([i for i, n in labels.items() if n.lower() in want], np.int32)


@dataclass
class Trajectory:
    frames: np.ndarray        # sampled frame indices
    R: np.ndarray             # [N,3,3] camera-to-world rotation
    C: np.ndarray             # [N,3] camera centre in world (metres)
    s: np.ndarray             # [N] arc length along the camera path (metres)
    inliers: np.ndarray       # [N] essential-matrix inliers of the step into this frame (0 for the first / fallback)
    ref: Optional[np.ndarray] = None   # [N,2] smoothed ground path (x, z) used as the s / lateral axis, if set


def visual_odometry(gray: List[np.ndarray], static_masks: List[np.ndarray], K: np.ndarray, step_m: Sequence[float],
                    frames: Sequence[int]) -> Trajectory:
    """Camera path from consecutive sampled frames. gray: images at the resolution K refers to; static_masks: uint8
    masks of pixels allowed for features; step_m[i]: metric distance driven from frame i-1 to i (telemetry)."""
    import cv2

    orb = cv2.ORB_create(3000)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    n = len(gray)
    R_wc = [np.eye(3)]
    C = [np.zeros(3)]
    inl = [0]
    kp_prev, des_prev = orb.detectAndCompute(gray[0], static_masks[0])
    for i in range(1, n):
        kp, des = orb.detectAndCompute(gray[i], static_masks[i])
        R_rel, t_dir, ninl = np.eye(3), np.array([0.0, 0.0, 1.0]), 0
        if des is not None and des_prev is not None and len(kp) > 30 and len(kp_prev) > 30:
            m = bf.match(des_prev, des)
            if len(m) > 30:
                p1 = np.float32([kp_prev[x.queryIdx].pt for x in m])
                p2 = np.float32([kp[x.trainIdx].pt for x in m])
                E, mask = cv2.findEssentialMat(p1, p2, K, method=cv2.RANSAC, prob=0.999, threshold=1.0)
                if E is not None and E.shape == (3, 3):
                    ninl, Rr, tr, _ = cv2.recoverPose(E, p1, p2, K, mask=mask)
                    if ninl >= 25:
                        # x2 = Rr x1 + tr ; camera 2 centre in camera-1 coordinates = -Rr^T tr
                        c = (-Rr.T @ tr).ravel()
                        if c[2] < 0:                 # the car drives forward: flip a sign-ambiguous solution
                            c = -c
                        R_rel, t_dir = Rr, c / (np.linalg.norm(c) + 1e-9)
        Rw = R_wc[-1]
        C.append(C[-1] + Rw @ (t_dir * float(step_m[i])))
        R_wc.append(Rw @ R_rel.T)
        inl.append(ninl)
        kp_prev, des_prev = kp, des
    C = np.array(C)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(C[:, [0, 2]], axis=0), axis=1))])
    return Trajectory(np.asarray(frames), np.array(R_wc), C, s, np.array(inl))


def smooth_trajectory(traj: Trajectory, window: int = 15) -> Trajectory:
    """Moving-average the camera path on the ground (x, z) and recompute s, so that the lateral axis used for lane lines
    and zone edges does not wiggle with the rotation noise of the odometry. Rotations are kept (the camera still looks
    where it looked); only the reference line is smoothed."""
    n = len(traj.C)
    if n < 5:
        return traj
    w = max(3, min(window, n if n % 2 else n - 1))
    pad = w // 2
    ref = np.zeros((n, 2))
    for i, j in enumerate((0, 2)):
        x = np.pad(traj.C[:, j], pad, mode="edge")
        ref[:, i] = np.convolve(x, np.ones(w) / w, mode="valid")[:n]
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(ref, axis=0), axis=1))])
    s *= (traj.s[-1] / s[-1]) if s[-1] > 0 else 1.0           # keep the metric length from the overlay speed
    return Trajectory(traj.frames, traj.R, traj.C, s, traj.inliers, ref)


def pixels_to_world(depth: np.ndarray, K: np.ndarray, R: np.ndarray, C: np.ndarray) -> np.ndarray:
    """[H,W] depth (z, metres) -> [H,W,3] world points."""
    h, w = depth.shape
    u, v = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    rays = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones_like(u)], -1)
    Xc = rays * depth[..., None]
    return Xc @ R.T + C


def ground_plane_depth(depth: np.ndarray, K: np.ndarray, road: np.ndarray, iters: int = 200, tol: float = 0.08,
                       max_z: float = 35.0, seed: int = 0, return_plane: bool = False):
    """Depth of every pixel on a plane fitted (RANSAC) to the road points closer than max_z, by intersecting the pixel
    rays with it; pixels whose ray does not hit the plane in front of the camera get 0. Removes the per-pixel noise of
    the monocular depth on the road, so lane lines and zone edges come out straight. None when no plane fits.
    return_plane: also return the plane (a, b, c) of y = a x + b z + c in camera coordinates (y down)."""
    none = (None, None) if return_plane else None
    h, w = depth.shape
    u, v = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    rays = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones_like(u)], -1)
    m = road & (depth > 0) & (depth < max_z)
    if m.sum() < 60:
        return none
    X = rays[m] * depth[m][:, None]
    rng = np.random.default_rng(seed)
    best, best_n = None, 0
    for _ in range(iters):
        a, b, c = X[rng.choice(len(X), 3, replace=False)]
        nrm = np.cross(b - a, c - a)
        nn = np.linalg.norm(nrm)
        if nn < 1e-6:
            continue
        nrm /= nn
        if abs(nrm[1]) < 0.8:                     # the road plane is roughly horizontal (camera y points down)
            continue
        d = -nrm @ a
        inl = np.abs(X @ nrm + d) < tol * np.maximum(1.0, X[:, 2] / 10)
        if inl.sum() > best_n:
            best, best_n = (nrm, d), int(inl.sum())
    if best is None or best_n < 0.3 * len(X):
        return none
    nrm, d = best
    inl = np.abs(X @ nrm + d) < tol * np.maximum(1.0, X[:, 2] / 10)
    A = np.c_[X[inl][:, 0], X[inl][:, 2], np.ones(inl.sum())]          # refine: y = a x + b z + c on the inliers
    coef, *_ = np.linalg.lstsq(A, X[inl][:, 1], rcond=None)
    nrm = np.array([coef[0], -1.0, coef[1]])
    dd = coef[2]
    denom = rays @ nrm
    with np.errstate(divide="ignore", invalid="ignore"):
        t = -dd / denom                                             # ray point t * r satisfies n . x + c = 0
    t = np.where(np.isfinite(t) & (t > 0) & (t < 200), t, 0.0)
    t = t.astype(np.float32)
    return (t, (float(coef[0]), float(coef[1]), float(coef[2]))) if return_plane else t


def fit_lane_lines(marking: np.ndarray, gdepth: np.ndarray, K: np.ndarray, z_range: Tuple[float, float] = (4.0, 35.0),
                   max_lines: int = 6, tol: float = 0.18, min_inliers: int = 12, min_span: float = 6.0,
                   max_slope: float = 0.35, seed: int = 0) -> List[Tuple[float, float]]:
    """Lane lines of one frame, in camera ground coordinates: lane-marking pixels are placed on the frame's own ground
    plane (gdepth = ground_plane_depth), giving (X lateral, Z forward); lines X = a + b Z roughly parallel to the
    heading (|b| <= max_slope) are found one after another with RANSAC. Dashes of one line add up along Z; crosswalk
    stripes and stop lines lie across the road and are rejected by the slope. Independent of the odometry."""
    h, w = marking.shape
    vv, uu = np.nonzero(marking & (gdepth >= z_range[0]) & (gdepth <= z_range[1]))
    if len(uu) < min_inliers:
        return []
    Z = gdepth[vv, uu].astype(np.float64)
    X = ((uu + 0.5) - K[0, 2]) / K[0, 0] * Z
    pts = np.c_[X, Z]
    rng = np.random.default_rng(seed)
    lines: List[Tuple[float, float]] = []
    left = np.ones(len(pts), bool)
    for _ in range(max_lines):
        idx = np.flatnonzero(left)
        if len(idx) < min_inliers:
            break
        best, best_in = None, None
        for _ in range(150):
            i, j = rng.choice(idx, 2, replace=False)
            dz = pts[j, 1] - pts[i, 1]
            if abs(dz) < 1.0:
                continue
            b = (pts[j, 0] - pts[i, 0]) / dz
            if abs(b) > max_slope:
                continue
            a = pts[i, 0] - b * pts[i, 1]
            inl = idx[np.abs(pts[idx, 0] - (a + b * pts[idx, 1])) < tol * np.maximum(1.0, pts[idx, 1] / 15)]
            if best_in is None or len(inl) > len(best_in):
                best, best_in = (a, b), inl
        if best is None or len(best_in) < min_inliers:
            break
        zs = pts[best_in, 1]
        if zs.max() - zs.min() < min_span:
            left[best_in] = False
            continue
        A = np.c_[np.ones(len(best_in)), pts[best_in, 1]]
        (a, b), *_ = np.linalg.lstsq(A, pts[best_in, 0], rcond=None)    # refine on the inliers
        if abs(b) <= max_slope and all(abs((a + b * 10) - (a2 + b2 * 10)) > 1.5 for a2, b2 in lines):
            lines.append((float(a), float(b)))
        left[best_in] = False
    return sorted(lines, key=lambda l: l[0] + l[1] * 10)


def project_ground_point(X: float, Z: float, plane: Tuple[float, float, float], K: np.ndarray) -> Tuple[float, float]:
    """Pixel (u, v) of the ground point (X lateral, Z forward) on the plane y = a x + b z + c (camera coordinates)."""
    a, b, c = plane
    Y = a * X + b * Z + c
    return K[0, 0] * X / Z + K[0, 2], K[1, 1] * Y / Z + K[1, 2]


def along_track(points_xz: np.ndarray, traj: Trajectory) -> Tuple[np.ndarray, np.ndarray]:
    """(s, lateral) of world points (…,2 in x,z) against the camera path; beyond the ends, extended along the end heading."""
    P = traj.ref if traj.ref is not None else traj.C[:, [0, 2]]
    shp = points_xz.shape[:-1]
    q = points_xz.reshape(-1, 2)
    best_d = np.full(len(q), np.inf)
    s_out = np.zeros(len(q))
    lat = np.zeros(len(q))
    segs = [(P[i], P[i + 1], traj.s[i]) for i in range(len(P) - 1) if np.linalg.norm(P[i + 1] - P[i]) > 1e-3]
    if not segs:                                   # car did not move: use the camera heading
        h = (traj.R[0] @ np.array([0, 0, 1.0]))[[0, 2]]
        h /= np.linalg.norm(h) + 1e-9
        d = q - P[0]
        return (d @ h).reshape(shp), (d[:, 0] * h[1] - d[:, 1] * h[0]).reshape(shp)
    for k, (a, b, s0) in enumerate(segs):
        ab = b - a
        L = np.linalg.norm(ab)
        h = ab / L
        d = q - a
        t = d @ h
        lo = -np.inf if k == 0 else 0.0
        hi = np.inf if k == len(segs) - 1 else L
        tc = np.clip(t, lo, hi)
        foot = a + np.outer(tc, h)
        dist = np.linalg.norm(q - foot, axis=1)
        better = dist < best_d
        best_d[better] = dist[better]
        s_out[better] = s0 + tc[better]
        lat[better] = (d[better, 0] * h[1] - d[better, 1] * h[0])
    return s_out.reshape(shp), lat.reshape(shp)


def carriageway(sem: np.ndarray, road_ids, sep_ids, occ_ids, ego_ids) -> np.ndarray:
    """Road surface connected to the ego position, bounded per row by separators; vehicles/people on it are kept."""
    h, w = sem.shape
    road = np.isin(sem, road_ids)
    sep = np.isin(sem, sep_ids)
    occ = np.isin(sem, occ_ids) & ~np.isin(sem, ego_ids)
    ego = np.isin(sem, ego_ids)
    passable = road | occ
    out = np.zeros((h, w), bool)
    cx = w // 2
    started = False
    for y in range(h - 1, -1, -1):
        if ego[y, cx] and not started:
            continue
        row = passable[y]
        if not row[cx]:
            xs = np.flatnonzero(road[y])
            if xs.size == 0:
                if started:
                    break
                continue
            cx = int(xs[np.argmin(np.abs(xs - cx))])
        started = True
        a = cx
        while a > 0 and passable[y, a - 1] and not sep[y, a - 1]:
            a -= 1
        b = cx
        while b < w - 1 and passable[y, b + 1] and not sep[y, b + 1]:
            b += 1
        out[y, a:b + 1] = road[y, a:b + 1] | occ[y, a:b + 1]
        cx = (a + b) // 2
    return out


MARKING = ("Lane Marking - General", "Lane Marking - Other", "Lane Marking (only) - Other")
LANE_W = 3.5


def yellow_marking_lat(rgb_small: np.ndarray, sem: np.ndarray, mark_ids, lat: np.ndarray, valid: np.ndarray,
                       min_px: int = 12) -> Optional[float]:
    """Lateral offset (metres, negative = left) of the yellow lane marking nearest to the ego path on the left, or None.
    In Vietnam the line between the two directions is yellow (QCVN 41:2024, vạch 1.1 / 1.3 / 1.4)."""
    import cv2

    hsv = cv2.cvtColor(rgb_small, cv2.COLOR_RGB2HSV)
    yellow = (hsv[..., 0] >= 15) & (hsv[..., 0] <= 40) & (hsv[..., 1] >= 70) & (hsv[..., 2] >= 90)
    asphalt = valid & ~np.isin(sem, mark_ids)
    if asphalt.sum() > 50 and np.median(hsv[..., 1][asphalt]) > 45 and 15 <= np.median(hsv[..., 0][asphalt]) <= 40:
        return None        # the road itself looks yellow (sodium street lights at night): white paint looks yellow too
    m = np.isin(sem, mark_ids) & yellow & valid & (lat < -0.5) & (lat > -15)
    if m.sum() < min_px:
        return None
    lats = np.sort(lat[m])
    return float(np.median(lats[-max(min_px, len(lats) // 3):]))      # the yellow line closest to us


def oncoming_boundary(tracks: Dict[int, List], traj: "Trajectory", fps: float, s_now: float,
                      window_m: float = 40.0) -> Optional[float]:
    """Lateral boundary between our direction and oncoming traffic that shares our road surface. tracks: track id ->
    [(frame, world point, box, cls, on_surface)], on_surface = the ground point lay on the road surface connected to the
    ego lane (not behind a median). Tracks moving against us (speed along the road below -1.5 m/s) that were on that
    surface mark an undivided two-way road; the boundary sits half a lane right of the closest one on the left."""
    lats = []
    for obs in tracks.values():
        if len(obs) < 3:
            continue
        pts = np.array([o[1][[0, 2]] for o in obs])
        fr = np.array([o[0] for o in obs], float)
        if fr[-1] - fr[0] < 0.4 * fps:
            continue
        s, lat = along_track(pts, traj)
        if np.polyfit(fr / fps, s, 1)[0] >= -1.5:
            continue
        on = np.array([bool(o[4]) for o in obs])
        near = (np.abs(s - s_now) < window_m) & on
        if near.any():
            lats.append(float(np.median(lat[near])))
    left = [l for l in lats if -15 < l < -1.0]
    # never inside our own lane: the boundary stays at least half a lane left of the ego path
    return min(max(left) + LANE_W / 2, -LANE_W / 2) if left else None


def direction_boundary(one_way: bool, oncoming: Optional[float], yellow: Optional[float]) -> Tuple[Optional[float], str]:
    """Left boundary of our carriageway (lateral, metres; None = no cut) and the cue it came from, in order of trust.
    Medians and barriers already bound the carriageway (see carriageway); without oncoming traffic on our surface or a
    yellow centre line there is no evidence the surface is two-way, so it is not cut."""
    if one_way:
        return None, "one-way"
    if oncoming is not None:
        return oncoming, "oncoming traffic"
    if yellow is not None:
        return yellow, "yellow centre line"
    return None, "median / one direction"


def lane_lines(pts_s: np.ndarray, pts_lat: np.ndarray, s_now: float, behind: float = 5.0, ahead: float = 30.0,
               lat_range: float = 15.0, bin_m: float = 0.25, min_sep: float = 2.2, min_frac: float = 0.04) -> List[float]:
    """Lateral offsets of the lane lines around s_now: lane-marking points of all frames (world (s, lateral)) within
    [s_now - behind, s_now + ahead] are histogrammed across the road; dashed lines pile up along s into peaks."""
    m = (pts_s >= s_now - behind) & (pts_s <= s_now + ahead) & (np.abs(pts_lat) <= lat_range)
    if m.sum() < 30:
        return []
    bins = np.arange(-lat_range, lat_range + bin_m, bin_m)
    h, _ = np.histogram(pts_lat[m], bins)
    h = np.convolve(h, np.array([1, 2, 3, 2, 1]) / 9.0, mode="same")
    centres = (bins[:-1] + bins[1:]) / 2
    floor = max(3.0, min_frac * h.sum() / 4)
    peaks = [i for i in range(1, len(h) - 1) if h[i] >= h[i - 1] and h[i] > h[i + 1] and h[i] >= floor]
    out: List[float] = []
    for i in sorted(peaks, key=lambda i: -h[i]):           # strongest first, then enforce a lane-width separation
        if all(abs(centres[i] - c) >= min_sep for c in out):
            out.append(float(centres[i]))
    return sorted(out)


def lanes_from_lines(lines: List[float], left_edge: Optional[float], right_edge: Optional[float],
                     min_w: float = 2.4, max_w: float = 4.6) -> List[Tuple[float, float]]:
    """Lanes (left, right lateral) between consecutive lane lines and the carriageway edges; gaps wider than one lane
    with no visible line are split evenly, gaps narrower than min_w are dropped."""
    bounds = sorted(set(([left_edge] if left_edge is not None else []) + lines + ([right_edge] if right_edge is not None else [])))
    lanes: List[Tuple[float, float]] = []
    for a, b in zip(bounds, bounds[1:]):
        w = b - a
        if w < min_w:
            continue
        k = max(1, int(round(w / LANE_W))) if w > max_w else 1
        for j in range(k):
            lanes.append((a + j * w / k, a + (j + 1) * w / k))
    return lanes


def lane_index(lanes: List[Tuple[float, float]], lat: float) -> Optional[int]:
    """1-based index (from the left) of the lane containing a lateral offset, or None."""
    for i, (a, b) in enumerate(lanes, 1):
        if a <= lat < b:
            return i
    return None


def vehicle_ground(box: Sequence[float], depth: np.ndarray, K: np.ndarray, R: np.ndarray, C: np.ndarray,
                   frame_wh: Tuple[int, int]) -> Optional[np.ndarray]:
    """World point under the rear of a vehicle box (1280-wide frame pixels): median depth of the bottom band of the box."""
    h, w = depth.shape
    sx, sy = w / frame_wh[0], h / frame_wh[1]
    x1, y1, x2, y2 = box
    u0, u1 = int(max(0, x1 * sx)), int(min(w, max(x1 * sx + 1, x2 * sx)))
    v1 = int(min(h - 1, y2 * sy))
    v0 = int(max(0, v1 - max(1, (y2 - y1) * sy * 0.15)))
    patch = depth[v0:v1 + 1, u0:u1]
    z = float(np.median(patch[patch > 0])) if (patch > 0).any() else 0.0
    if z <= 0:
        return None
    u, v = (x1 + x2) / 2 * sx, y2 * sy
    Xc = np.array([(u - K[0, 2]) / K[0, 0] * z, (v - K[1, 2]) / K[1, 1] * z, z])
    return R @ Xc + C
