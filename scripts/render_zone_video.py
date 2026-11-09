"""Draw the pipeline's regulatory zones on the clip videos, for watching the result.

    python scripts/render_zone_video.py --work results/kaggle_vlm_run/out/results/work_I4 \
        --clips-dir data/subset_for_test/videos --labels data/subset_for_test_v2 \
        --telemetry results/telemetry/subset_for_test --out results/zone_videos --concat demo.mp4

Per frame:
    boxes        detector tracks with their QCVN code (green: the sign has a zone; grey: not a regulation sign)
    top panel    regulations in force at this frame (from zones.jsonl), with speed and status; rejected ones in grey
    bottom bars  zone of every regulation along the clip: SYSTEM (pipeline) and LABEL (corrected labels), with the
                 current frame as a white line and labelled junctions as ticks
The pipeline's zone is on the s axis (smoke config: constant 8 m/s), converted back to frames with --speed-mps.
Writes <out>/<clip>.mp4 (H.264 via imageio-ffmpeg) and, with --concat, all clips joined into one file.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.utils.config import project_paths  # noqa: E402

W_OUT = 1280
BAR_H = 26
GREEN, GREY, AMBER, BLUE = (46, 160, 90), (150, 150, 150), (230, 160, 40), (60, 120, 200)
FONT = "C:/Windows/Fonts/arial.ttf"
FONT_B = "C:/Windows/Fonts/arialbd.ttf"


def font(size: int, bold: bool = False):
    try:
        return ImageFont.truetype(FONT_B if bold else FONT, size)
    except OSError:
        return ImageFont.load_default()


def read_jsonl(p: Path) -> List[Dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def load_clip(work: Path, clip: str, onto, fps: float, speed_mps: float) -> Dict:
    d = work / clip
    cmap = onto.class_map()
    tracks = []
    for t in read_jsonl(d / "tracks.jsonl"):
        cls = t["cls_topk"][0][0] if t["cls_topk"] else "?"
        tracks.append({"frames": t["frames"], "boxes": t["boxes"], "code": cmap.get(cls), "cls": cls,
                       "conf": t["cls_topk"][0][1] if t["cls_topk"] else 0})
    params = {}
    for r in read_jsonl(d / "ir.jsonl"):
        p = (r.get("semantic") or {}).get("param") or {}
        if p.get("speed_kmh"):
            params[r["regulation_id"]] = p["speed_kmh"]
    to_f = lambda s: None if s is None else int(round(s / speed_mps * fps))  # noqa: E731
    regs = []
    for z in read_jsonl(d / "zones.jsonl"):
        sign = z.get("sign") or z.get("detector_sign")
        # same filter as packet.skip_unmapped: tracks whose detector class has no ontology code get no regulation
        if not sign or sign not in onto.main_codes() or z.get("detector_sign") not in onto.main_codes():
            continue
        ok = bool(z.get("zone")) and not z.get("abstain")
        regs.append({"sign": sign, "ok": ok, "start": to_f(z["zone"][0] if ok else z.get("start_s")),
                     "end": to_f(z["zone"][1]) if ok else None, "end_type": z.get("end_type"),
                     "abstain": z.get("abstain") or [], "speed": params.get(z["regulation"])})
    return {"tracks": tracks, "regs": regs}


def load_labels(labels: Optional[Path], clip: str) -> Dict:
    if not labels or not (labels / f"{clip}.json").exists():
        return {"regs": [], "events": []}
    d = json.loads((labels / f"{clip}.json").read_text(encoding="utf-8"))
    regs = [{"sign": r["sign"], "start": r["frame_start"], "end": r.get("frame_end"),
             "not_passed": "[not_passed]" in (r.get("note") or ""), "speed": (r.get("params") or {}).get("speed_kmh")}
            for r in d.get("regulations") or []]
    return {"regs": regs, "events": d.get("events") or []}


def load_speed(tel: Optional[Path], clip: str) -> List:
    if not tel or not (tel / f"{clip}.csv").exists():
        return []
    return [(int(r["frame"]), float(r["speed_kmh"])) for r in csv.DictReader((tel / f"{clip}.csv").open(encoding="utf-8"))
            if r["speed_kmh"]]


def ego_s(speed: List, n: int, fps: float, default_mps: float) -> List[float]:
    """s(f) in metres: overlay speed interpolated per frame and integrated; constant speed without an overlay."""
    if len(speed) < 2:
        return [default_mps * f / fps for f in range(n)]
    fr = np.array([p[0] for p in speed], float)
    v = np.interp(np.arange(n), fr, np.array([p[1] for p in speed], float)) / 3.6
    return list(np.concatenate([[0.0], np.cumsum((v[1:] + v[:-1]) / 2 / fps)]))


def horizon(video: Path, W: int, H: int) -> tuple:
    """Vanishing point (x, y) in output pixels from Hough lines of the road on a few frames; fallback mid-frame."""
    cap = cv2.VideoCapture(str(video))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    pts = []
    for f in np.linspace(0, max(n - 1, 0), 6).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(f))
        ok, img = cap.read()
        if not ok:
            continue
        hsv = cv2.cvtColor(cv2.resize(img, (W, H)), cv2.COLOR_BGR2HSV)
        paint = ((hsv[..., 1] < 50) & (hsv[..., 2] > 170)).astype(np.uint8) * 255   # white lane paint, not fences
        g = cv2.Canny(paint, 50, 150)
        g[: int(H * 0.4)] = 0
        g[int(H * 0.85):] = 0
        ls = cv2.HoughLinesP(g, 1, np.pi / 180, 30, minLineLength=H // 20, maxLineGap=40)
        if ls is None:
            continue
        segs = [l[0] for l in ls if 0.3 < abs((l[0][3] - l[0][1]) / ((l[0][2] - l[0][0]) or 1e-6)) < 3]
        left = [s for s in segs if (s[3] - s[1]) * (s[2] - s[0]) < 0]
        right = [s for s in segs if (s[3] - s[1]) * (s[2] - s[0]) > 0]
        for a in left[:20]:
            for b in right[:20]:
                x1, y1, x2, y2 = map(float, a)
                x3, y3, x4, y4 = map(float, b)
                d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
                if abs(d) < 1e-6:
                    continue
                px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / d
                py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / d
                if 0.38 * W < px < 0.62 * W and 0.25 * H < py < 0.65 * H:
                    pts.append((px, py))
    cap.release()
    if len(pts) < 5:
        return W / 2, 0.45 * H
    return float(np.median([p[0] for p in pts])), float(np.median([p[1] for p in pts]))


def ground_band(dr, vp, d0: float, d1: float, W: int, H: int, col, cam_h: float = 1.3, half_w: float = 1.75,
                focal: float = 0.35):
    """Fill the ego lane between distances d0 < d1 metres ahead (flat road, pinhole, camera height cam_h).
    Returns the image y of the near and far edges."""
    xv, yv = vp
    f = focal * W
    y_of = lambda d: yv + f * cam_h / d  # noqa: E731
    ya, yb = min(y_of(max(d0, 1.0)), H - 1), y_of(d1)
    k = half_w / cam_h
    poly = [(xv - (ya - yv) * k, ya), (xv + (ya - yv) * k, ya), (xv + (yb - yv) * k, yb), (xv - (yb - yv) * k, yb)]
    dr.polygon(poly, fill=col)
    return ya, yb


def load_roadmap(d: Optional[Path], clip: str) -> Optional[Dict]:
    """Per-frame maps from the Kaggle verdict-road-maps notebook: road, lane marking, ego vehicle masks and metric depth."""
    if not d or not (d / f"{clip}.npz").exists():
        return None
    z = np.load(d / f"{clip}.npz")
    return {"frames": z["frames"], "road": z["road"], "marking": z["marking"], "ego": z["ego"],
            "depth": z["depth_q"].astype(np.float32) * 0.25}


def ego_lane(road: np.ndarray, marking: np.ndarray, ego: np.ndarray, depth: np.ndarray, half_w_m: float = 1.75,
             focal_frac: float = 0.42) -> np.ndarray:
    """Ego-lane mask on the small map: walk up from the bonnet; on each row the lane spans from the nearest lane marking
    left of the lane centre to the nearest one right of it, else +-half_w_m from the centre using the metric depth;
    the centre follows the previous row so the lane can curve."""
    h, w = road.shape
    drive = road & ~ego
    lane = np.zeros_like(road)
    cx = w / 2
    f_px = focal_frac * w
    rows = [y for y in range(h - 1, -1, -1) if drive[y].any()]
    for y in rows:
        z = float(np.median(depth[y][drive[y]])) if drive[y].any() else 0
        if z <= 0 or z > 70:
            continue
        half_px = half_w_m * f_px / z
        if half_px < 1:
            break
        xs = np.flatnonzero(marking[y])
        lm = xs[(xs < cx - 0.3 * half_px) & (xs > cx - 1.8 * half_px)]
        rm = xs[(xs > cx + 0.3 * half_px) & (xs < cx + 1.8 * half_px)]
        x0 = lm.max() if lm.size else cx - half_px
        x1 = rm.min() if rm.size else cx + half_px
        if lm.size and not rm.size:
            x1 = x0 + 2 * half_px
        if rm.size and not lm.size:
            x0 = x1 - 2 * half_px
        a, b = int(max(0, round(x0))), int(min(w, round(x1)))
        lane[y, a:b] = drive[y, a:b]
        if lane[y].any():
            cx = 0.7 * cx + 0.3 * (a + b) / 2
    return lane


def box_at(t: Dict, f: int, tol: int):
    fr = t["frames"]
    if not fr or f < fr[0] - tol or f > fr[-1] + tol:
        return None
    i = min(range(len(fr)), key=lambda k: abs(fr[k] - f))
    return t["boxes"][i] if abs(fr[i] - f) <= tol else None


def collapse(regs: List[Dict]) -> List[Dict]:
    """One entry per sign code: the earliest accepted zone, else the earliest rejected candidate."""
    out: Dict[str, Dict] = {}
    for r in sorted(regs, key=lambda r: (not r.get("ok", True), r["start"] if r["start"] is not None else 1e9)):
        out.setdefault(r["sign"], r)
    return list(out.values())


class GeoClip:
    """Zone geometry for one clip from the verdict-geo-maps notebook (see verdict.geometry.zone_map)."""

    def __init__(self, npz: Path, labels: Dict[int, str], video: Path, s_tel: List[float], fps: float,
                 one_way: bool = False):
        from verdict.geometry import zone_map as zm

        z = np.load(npz)
        self.zm = zm
        self.frames, self.sem, self.depth, self.K, self.veh = z["frames"], z["sem"], z["depth"].astype(np.float32), z["K"], z["veh"]
        self.road, self.sep = zm.ids(labels, zm.ROAD), zm.ids(labels, zm.SEPARATOR)
        self.occ, self.ego = zm.ids(labels, zm.OCCLUDER), zm.ids(labels, zm.EGO)
        self.mark = zm.ids(labels, zm.MARKING)
        self.one_way = one_way
        self.rgb_small: List[np.ndarray] = []
        static = zm.ids(labels, zm.STATIC)
        cap = cv2.VideoCapture(str(video))
        self.frame_wh = None
        gray, masks = [], []
        want = set(int(f) for f in self.frames)
        f = 0
        while True:
            ok, img = cap.read()
            if not ok:
                break
            if f in want:
                img = cv2.resize(img, (1280, int(img.shape[0] * 1280 / img.shape[1])))
                self.frame_wh = (img.shape[1], img.shape[0])
                gray.append(cv2.cvtColor(cv2.resize(img, (640, 360)), cv2.COLOR_BGR2GRAY))
                hh, ww = self.sem[0].shape
                self.rgb_small.append(cv2.cvtColor(cv2.resize(img, (ww, hh), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB))
                k = len(gray) - 1
                masks.append(cv2.resize(np.isin(self.sem[k], static).astype(np.uint8) * 255, (640, 360),
                                        interpolation=cv2.INTER_NEAREST))
            f += 1
        cap.release()
        Km = np.median(self.K, axis=0)
        K640 = Km.copy()
        K640[:2] *= 2.0
        s_at = [s_tel[min(int(fr), len(s_tel) - 1)] for fr in self.frames]
        steps = [0.0] + [max(0.05, s_at[i] - s_at[i - 1]) for i in range(1, len(s_at))]
        self.traj = zm.visual_odometry(gray, masks, K640, steps, self.frames)
        self.traj = zm.smooth_trajectory(self.traj, window=max(5, int(round(1.5 * fps / max(1, int(self.frames[1] - self.frames[0]) if len(self.frames) > 1 else 1)))))
        self.Km = Km
        self.cache: Dict[int, Dict] = {}
        self.fps = fps
        # vehicle tracks in world coordinates
        # road surface connected to the ego lane (before any direction cut), to tell oncoming traffic on our surface
        # from oncoming traffic behind a median
        self.cw0 = [zm.carriageway(self.sem[k], self.road, self.sep, self.occ, self.ego) & (self.depth[k] > 0)
                    for k in range(len(self.frames))]
        # road geometry from a fitted ground plane instead of the noisy per-pixel depth (falls back to the depth)
        self.gdepth, self.planes = [], []
        for k in range(len(self.frames)):
            g, pl = zm.ground_plane_depth(self.depth[k], self.K[k], np.isin(self.sem[k], self.road) & ~np.isin(self.sem[k], self.ego),
                                          return_plane=True)
            self.gdepth.append(g if g is not None else self.depth[k])
            self.planes.append(pl)
        self.vworld: Dict[int, List] = {}
        for fr, tid, cls, *box in self.veh.tolist():
            k = int(np.argmin(np.abs(self.frames - fr)))
            p = zm.vehicle_ground(box, self.gdepth[k], self.K[k], self.traj.R[k], self.traj.C[k], self.frame_wh)
            if p is not None:
                self.vworld.setdefault(int(tid), []).append((int(fr), p, box, int(cls), self.on_mask(self.cw0[k], box)))

    def lane_tracks(self) -> List[List[Tuple[float, float]]]:
        """Lane lines of every processed frame (X = a + b Z in the frame's ground coordinates, fit_lane_lines), smoothed
        over time: a line is matched to the previous frame's by its offset at 10 m (within 0.8 m) and averaged; only
        lines seen in at least 3 of the last 5 frames are kept, so single-frame noise does not show."""
        if getattr(self, "_lane_tracks", None) is None:
            tracks: List[Dict] = []
            out = []
            for k in range(len(self.frames)):
                m = np.isin(self.sem[k], self.mark) & self.cw0[k]
                lines = self.zm.fit_lane_lines(m, self.gdepth[k], self.K[k]) if self.planes[k] is not None else []
                for t in tracks:
                    t["miss"] += 1
                for a, b in lines:
                    x10 = a + b * 10
                    near = [t for t in tracks if abs((t["a"] + t["b"] * 10) - x10) < 0.8]
                    if near:
                        t = min(near, key=lambda t: abs((t["a"] + t["b"] * 10) - x10))
                        t["a"], t["b"] = 0.6 * t["a"] + 0.4 * a, 0.6 * t["b"] + 0.4 * b
                        t["hits"] = min(t["hits"] + 1, 5)
                        t["miss"] = 0
                    else:
                        tracks.append({"a": a, "b": b, "hits": 1, "miss": 0})
                tracks = [t for t in tracks if t["miss"] <= 4]
                for t in tracks:
                    if t["miss"]:
                        t["hits"] = max(0, t["hits"] - 1)
                out.append(sorted([(t["a"], t["b"]) for t in tracks if t["hits"] >= 3], key=lambda l: l[0] + l[1] * 10))
            self._lane_tracks = out
        return self._lane_tracks

    def lanes_at(self, f: int) -> Dict:
        """Lane lines of our carriageway at frame f (ground coordinates of that frame), the lanes between consecutive
        lines (2.4 - 4.6 m wide at 10 m), and the ego lane (1-based from the left; the camera is at X = 0)."""
        k = int(np.argmin(np.abs(self.frames - f)))
        lines = self.lane_tracks()[k]
        lanes = []
        for (a1, b1), (a2, b2) in zip(lines, lines[1:]):
            wdt = (a2 + b2 * 10) - (a1 + b1 * 10)
            if 2.4 <= wdt <= 4.6:
                lanes.append(((a1, b1), (a2, b2)))
        ego = next((i for i, (l, r) in enumerate(lanes, 1) if l[0] + l[1] * 5 <= 0 < r[0] + r[1] * 5), None)
        return {"k": k, "lines": lines, "lanes": lanes, "ego": ego, "plane": self.planes[k]}

    def lane_of_box(self, k: int, box, lanes) -> Optional[int]:
        """Lane index of a vehicle from its ground point in frame k's ground coordinates."""
        if not lanes:
            return None
        g = self.gdepth[k]
        hh, ww = g.shape
        u = (box[0] + box[2]) / 2 * ww / self.frame_wh[0]
        v = min(hh - 1, max(0, int(box[3] * hh / self.frame_wh[1]) - 1))
        Z = float(g[v, int(min(ww - 1, max(0, u)))])
        if Z <= 0:
            return None
        X = (u - self.K[k][0, 2]) / self.K[k][0, 0] * Z
        for i, (l, r) in enumerate(lanes, 1):
            if l[0] + l[1] * Z <= X < r[0] + r[1] * Z:
                return i
        return None

    def maps(self, k: int) -> Dict:
        if k not in self.cache:
            zm = self.zm
            d = np.where(np.isin(self.sem[k], self.road) | np.isin(self.sem[k], self.occ), self.gdepth[k], self.depth[k])
            P = zm.pixels_to_world(d, self.K[k], self.traj.R[k], self.traj.C[k])
            s, lat = zm.along_track(P[..., [0, 2]], self.traj)
            valid = d > 0
            cw = self.cw0[k] & valid
            surface = cw & np.isin(self.sem[k], self.road)     # what gets painted: road, not the vehicles on it
            # left boundary of our direction: one-way > oncoming traffic on this surface > yellow centre line > no cut
            fr = int(self.frames[k])
            bound, cue = zm.direction_boundary(
                self.one_way,
                zm.oncoming_boundary(self.vworld, self.traj, self.fps, self.s_of_frame(fr)),
                zm.yellow_marking_lat(self.rgb_small[k], self.sem[k], self.mark, lat, cw))
            if bound is not None:
                cw = cw & (lat >= bound)
                surface = surface & (lat >= bound)
            self.cache = {k: {"s": s, "lat": lat, "cw": cw, "surface": surface, "cue": cue}}   # one frame: in order
        return self.cache[k]

    def on_mask(self, mask: np.ndarray, box) -> bool:
        """Is the ground point of a box (1280-wide frame pixels) on the given small-map mask (2-pixel tolerance)?"""
        hh, ww = mask.shape
        u = int(min(ww - 1, max(0, (box[0] + box[2]) / 2 * ww / self.frame_wh[0])))
        v = int(min(hh - 1, max(0, box[3] * hh / self.frame_wh[1] - 1)))
        return bool(mask[max(0, v - 2):v + 1, max(0, u - 2):u + 3].any())

    def s_of_frame(self, f: int) -> float:
        return float(np.interp(f, self.frames, self.traj.s))

    def vehicles_at(self, f: int, zones: List[Tuple[float, float, str]]) -> List[Dict]:
        """Vehicles seen within 2 frames of f, with their s, whether inside a zone and whether stopped."""
        out = []
        for tid, obs in self.vworld.items():
            near = [o for o in obs if abs(o[0] - f) <= 2]
            if not near:
                continue
            fr, p, box, cls, _ = near[0]
            s, lat = self.zm.along_track(p[[0, 2]][None], self.traj)
            s = float(s[0])
            past = [o for o in obs if fr - self.fps * STOP_WINDOW_S <= o[0] <= fr]
            speed = None
            if len(past) >= 2 and past[-1][0] > past[0][0]:
                speed = float(np.linalg.norm((past[-1][1] - past[0][1])[[0, 2]]) / ((past[-1][0] - past[0][0]) / self.fps))
            stopped = speed is not None and speed < self.zm.STOP_MPS and (past[-1][0] - past[0][0]) / self.fps >= self.zm.STOP_S
            k = int(np.argmin(np.abs(self.frames - fr)))
            on_cw = self.on_mask(self.maps(k)["cw"], box)
            inside = [code for s0, s1, code in zones if s0 <= s < s1] if on_cw else []
            out.append({"box": box, "p": p, "s": s, "lat": float(lat[0]), "inside": inside, "stopped": stopped,
                        "speed": speed})
        return out


STOP_WINDOW_S = 2.0
NO_STOP_CODES = ("P.130", "P.131a", "P.131b", "P.131c")


def lane_overlay(rm: Dict, k: int, lanes: Dict, regs: List[Dict], s_of: List[float], f: int, n: int, size):
    """RGBA overlay (output size) of the zones on the ego lane, from metric depth: green where the lane is inside a zone,
    a bright line where a zone starts, red where it ends."""
    if k not in lanes:
        lanes[k] = ego_lane(rm["road"][k], rm["marking"][k], rm["ego"][k], rm["depth"][k])
    lane, depth = lanes[k], rm["depth"][k]
    h, w = lane.shape
    rgba = np.zeros((h, w, 4), np.uint8)
    for r in regs:
        d_start = s_of[min(r["start"], n - 1)] - s_of[f]
        d_end = None if r["end"] is None else s_of[min(r["end"], n - 1)] - s_of[f]
        if d_end is not None and d_end <= 0:
            continue
        inside = lane & (depth >= max(d_start, 0)) & (depth <= (d_end if d_end is not None else 1e9))
        rgba[inside] = (46, 200, 110, 90)
        if d_start > 0:
            rgba[lane & (np.abs(depth - d_start) < max(0.6, 0.04 * d_start))] = (90, 255, 150, 230)
        if d_end is not None:
            rgba[lane & (np.abs(depth - d_end) < max(0.6, 0.04 * d_end))] = (255, 80, 80, 230)
    return Image.fromarray(rgba, "RGBA").resize(size, Image.NEAREST)


def draw_geo(canvas: Image.Image, geo: "GeoClip", f: int, regs: List[Dict], H: int, f_small, f_mid,
             entry_codes: frozenset = frozenset()) -> None:
    """Zone on the carriageway (world-anchored), vehicles inside / stopped, and a top-down inset of the road.
    Signs of extent kind road_entry (no-entry, Art. 26.3) have no zone: they are drawn as a line at the entry point."""
    k = int(np.argmin(np.abs(geo.frames - f)))
    m = geo.maps(k)
    zones = [(geo.s_of_frame(r["start"]), geo.s_of_frame(r["end"]) if r["end"] is not None else np.inf, r["sign"])
             for r in regs if r["sign"] not in entry_codes]
    entries = [(geo.s_of_frame(r["start"]), r["sign"]) for r in regs if r["sign"] in entry_codes]
    h, w = m["cw"].shape
    rgba = np.zeros((h, w, 4), np.uint8)
    for s0, s1, code in zones:
        rgba[m["surface"] & (m["s"] >= s0) & (m["s"] < s1)] = (46, 200, 110, 95)
        rgba[m["surface"] & (np.abs(m["s"] - s0) < 0.8)] = (90, 255, 150, 235)
        if np.isfinite(s1):
            rgba[m["surface"] & (np.abs(m["s"] - s1) < 0.8)] = (255, 80, 80, 235)
    for s0, code in entries:      # no-entry signs (Art. 26.3): a line at the point of entry, no area
        rgba[m["surface"] & (np.abs(m["s"] - s0) < 0.8)] = (255, 200, 60, 235)
    ov = Image.fromarray(rgba, "RGBA").resize((W_OUT, H), Image.Resampling.BILINEAR)
    canvas.paste(ov, (0, 0), ov)
    dr = ImageDraw.Draw(canvas, "RGBA")
    s_ego = geo.s_of_frame(f)
    y_txt = H - 150
    for s0, s1, code in zones:
        if s0 - s_ego > 0.5:
            dr.text((W_OUT // 2 + 140, y_txt), f"{code} zone starts in ~{s0 - s_ego:.0f} m", font=f_mid,
                    fill=(90, 255, 150), stroke_width=2, stroke_fill=(0, 0, 0))
            y_txt -= 24
    for s0, code in entries:
        if s0 - s_ego > 0.5:
            dr.text((W_OUT // 2 + 140, y_txt), f"{code} no-entry point in ~{s0 - s_ego:.0f} m", font=f_mid,
                    fill=(255, 200, 60), stroke_width=2, stroke_fill=(0, 0, 0))
            y_txt -= 24
    ln = geo.lanes_at(f)
    # lane lines on the road ahead (fitted on this frame's ground plane), the ego lane slightly brighter
    if ln["plane"] is not None and ln["lines"]:
        Kk = geo.K[ln["k"]]
        sx_, sy_ = W_OUT / w, H / h
        zs = np.arange(4.0, 40.0, 1.0)
        proj = lambda a_, b_: [(u_ * sx_, v_ * sy_) for u_, v_ in  # noqa: E731
                               (geo.zm.project_ground_point(a_ + b_ * z, z, ln["plane"], Kk) for z in zs)]
        if ln["ego"] is not None:
            l_, r_ = ln["lanes"][ln["ego"] - 1]
            poly = proj(*l_) + proj(*r_)[::-1]
            dr.polygon([(x, min(y, H * 0.82)) for x, y in poly], fill=(255, 255, 255, 40))
        for a_, b_ in ln["lines"]:
            pts = [(x, y) for x, y in proj(a_, b_) if 0 <= y <= H * 0.82]
            if len(pts) >= 2:
                dr.line(pts, fill=(90, 220, 255, 235), width=4)
    if ln["lanes"]:
        txt = f"{len(ln['lanes'])} lanes seen" + (f", ego in lane {ln['ego']} (from left)" if ln["ego"] else "")
        dr.text((20, H - 150), txt, font=f_mid, fill=(90, 220, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    vs = geo.vehicles_at(f, zones)
    for v in vs:
        v["lane"] = geo.lane_of_box(ln["k"], v["box"], ln["lanes"])
    for v in vs:
        sx, sy = W_OUT / geo.frame_wh[0], H / geo.frame_wh[1]
        x1, y1, x2, y2 = v["box"][0] * sx, v["box"][1] * sy, v["box"][2] * sx, v["box"][3] * sy
        bad = v["stopped"] and any(c in NO_STOP_CODES for c in v["inside"])
        col = (235, 50, 50) if bad else (245, 160, 40) if v["inside"] else (170, 170, 170)
        dr.rectangle([x1, y1, x2, y2], outline=col, width=3 if v["inside"] else 1)
        if v["inside"]:
            tag = ("STOPPED in " if v["stopped"] else "in ") + ",".join(v["inside"]) +                   (f" | lane {v['lane']}" if v.get("lane") else "")
            dr.text((x1, y2 + 2), tag, font=f_small, fill=col, stroke_width=2, stroke_fill=(0, 0, 0))
    # top-down inset: ego at the bottom centre, heading up, 3 px per metre
    S, sc = 240, 3.0
    x0, y0 = W_OUT - S - 10, 10
    dr.rectangle([x0, y0, x0 + S, y0 + S], fill=(15, 20, 25, 200))
    Rk, Ck = geo.traj.R[k], geo.traj.C[k]
    fwd = (Rk @ np.array([0, 0, 1.0]))[[0, 2]]
    fwd /= np.linalg.norm(fwd) + 1e-9
    right = np.array([fwd[1], -fwd[0]])

    def to_px(p):
        d = np.asarray(p)[[0, 2]] - Ck[[0, 2]]
        return x0 + S / 2 + float(d @ right) * sc, y0 + S - 25 - float(d @ fwd) * sc

    pts = [to_px(c) for c in geo.traj.C]
    dr.line(pts, fill=(140, 140, 140), width=2)
    for s0, s1, _ in zones:
        seg = [to_px(c) for c, s in zip(geo.traj.C, geo.traj.s) if s0 <= s < s1]
        last = geo.traj.C[-1]
        if np.isinf(s1) and len(geo.traj.C) > 1:              # open zone: continue ahead of the last pose
            hdg = (geo.traj.R[-1] @ np.array([0, 0, 1.0]))
            seg.append(to_px(last + hdg * 40))
        if len(seg) >= 2:
            dr.line(seg, fill=(46, 200, 110), width=9)
    for v in vs:
        bad = v["stopped"] and any(c in NO_STOP_CODES for c in v["inside"])
        col = (235, 50, 50) if bad else (245, 160, 40) if v["inside"] else (170, 170, 170)
        cx, cy = to_px(v["p"])
        if x0 < cx < x0 + S and y0 < cy < y0 + S:
            dr.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=col)
    ex, ey = x0 + S / 2, y0 + S - 25
    dr.polygon([(ex, ey - 9), (ex - 6, ey + 6), (ex + 6, ey + 6)], fill=(255, 255, 255))
    dr.text((x0 + 6, y0 + 4), "top view (approx.)", font=f_small, fill=(220, 220, 220))
    for a_, b_ in ln["lines"]:                              # lane lines in the frame's ground coordinates
        pts = [(x0 + S / 2 + (a_ + b_ * z) * sc, y0 + S - 25 - z * sc) for z in np.arange(0.0, 70.0, 2.0)]
        pts = [(x, y) for x, y in pts if x0 < x < x0 + S and y0 < y < y0 + S]
        if len(pts) >= 2:
            dr.line(pts, fill=(90, 220, 255), width=1)
    dr.text((x0 + 6, y0 + S - 20), f"our side: {m['cue']}", font=f_small, fill=(220, 220, 220))


def render(clip: str, video: Path, data: Dict, gold: Dict, speed: List, onto, out: Path, ffmpeg: str,
           road: bool = True, roadmap: Optional[Dict] = None, geo: Optional["GeoClip"] = None) -> None:
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    W0, H0 = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    sc = W_OUT / W0
    H = int(H0 * sc) // 2 * 2
    sys_regs, gold_regs = collapse(data["regs"]), collapse(gold["regs"])
    rows = [("SYSTEM", r) for r in sys_regs] + [("LABEL", r) for r in gold_regs]
    bar_area = 30 + BAR_H * max(1, len(rows))
    Ht = H + bar_area + (bar_area % 2)
    proc = subprocess.Popen([ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_OUT}x{Ht}",
                             "-r", f"{fps}", "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23",
                             str(out)], stdin=subprocess.PIPE)
    f_small, f_mid, f_big = font(15), font(17), font(20, True)
    names = {c: onto.entries[c]["name"] for c in onto.main_codes()}
    s_of = ego_s(speed, n, fps, 8.0)
    vp = horizon(video, W_OUT, H)
    hood = H * 0.80          # band stops above the bonnet
    far_m = 60.0
    lanes: Dict[int, np.ndarray] = {}
    x_of = lambda f: int(140 + (W_OUT - 160) * f / max(1, n - 1))  # noqa: E731
    for f in range(n):
        ok, img = cap.read()
        if not ok:
            break
        img = cv2.resize(img, (W_OUT, H))
        canvas = Image.new("RGB", (W_OUT, Ht), (24, 28, 34))
        canvas.paste(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)), (0, 0))
        dr = ImageDraw.Draw(canvas, "RGBA")
        zone_regs = [r for r in sys_regs if road and r["ok"] and r["start"] is not None]
        if geo is not None:
            draw_geo(canvas, geo, f, zone_regs, H, f_small, f_mid,
                     frozenset(c for c in onto.main_codes() if onto.extent_kind(c) == "road_entry"))
            dr = ImageDraw.Draw(canvas, "RGBA")
            zone_regs = []
        if roadmap is not None and zone_regs:
            # zone on the ego lane from segmentation + metric depth (see load_roadmap / ego_lane)
            k = int(np.argmin(np.abs(roadmap["frames"] - f)))
            ov = lane_overlay(roadmap, k, lanes, zone_regs, s_of, f, n, (W_OUT, H))
            canvas.paste(ov, (0, 0), ov)
            dr = ImageDraw.Draw(canvas, "RGBA")
            for r in zone_regs:
                d_start = s_of[min(r["start"], n - 1)] - s_of[f]
                if 0 < d_start < 60:
                    dr.text((W_OUT // 2 + 120, H - 150), f"{r['sign']} zone starts in ~{d_start:.0f} m", font=f_mid,
                            fill=(90, 255, 150), stroke_width=2, stroke_fill=(0, 0, 0))
            zone_regs = []
        # zone on the road: distances ahead from the overlay-speed s axis (approximate flat-road projection)
        cam_near = max(1.5, 1.3 * 0.35 * W_OUT / max(hood - vp[1], 1))   # distance seen at the bonnet edge
        for r in zone_regs:
            d_start = s_of[min(r["start"], n - 1)] - s_of[f]
            d_end = None if r["end"] is None else s_of[min(r["end"], n - 1)] - s_of[f]
            if d_end is not None and d_end <= cam_near:
                continue
            near, far = max(d_start, cam_near), (far_m if d_end is None else min(d_end, far_m))
            if near >= far:
                continue
            ya, yb = ground_band(dr, vp, near, far, W_OUT, H, (46, 200, 110, 70))
            if d_start > cam_near:
                k = 1.75 / 1.3
                dr.line([(vp[0] - (ya - vp[1]) * k, ya), (vp[0] + (ya - vp[1]) * k, ya)], fill=(80, 255, 140), width=4)
                dr.text((vp[0] + (ya - vp[1]) * k + 8, ya - 10), f"{r['sign']} zone starts ~{d_start:.0f} m",
                        font=f_small, fill=(80, 255, 140), stroke_width=2, stroke_fill=(0, 0, 0))
            if d_end is not None and d_end < far_m:
                k = 1.75 / 1.3
                dr.line([(vp[0] - (yb - vp[1]) * k, yb), (vp[0] + (yb - vp[1]) * k, yb)], fill=(255, 90, 90), width=4)
                dr.text((vp[0] + (yb - vp[1]) * k + 8, yb - 10), f"{r['sign']} ends", font=f_small, fill=(255, 120, 120),
                        stroke_width=2, stroke_fill=(0, 0, 0))
        # boxes
        for t in data["tracks"]:
            b = box_at(t, f, 2)
            if not b:
                continue
            reg = t["code"] in onto.main_codes()
            col = GREEN if reg else GREY
            x1, y1, x2, y2 = (b["x1"] * sc, b["y1"] * sc, b["x2"] * sc, b["y2"] * sc)
            dr.rectangle([x1, y1, x2, y2], outline=col, width=3 if reg else 1)
            if reg:
                dr.text((x1, max(0, y1 - 20)), f"{t['code']} {t['conf']:.2f}", font=f_small, fill=col, stroke_width=2,
                        stroke_fill=(0, 0, 0))
        # panel: regulations in force
        active = [r for r in sys_regs if r["ok"] and r["start"] is not None and r["start"] <= f
                  and (r["end"] is None or f < r["end"])]
        rejected = [r for r in sys_regs if not r["ok"] and r["start"] is not None and r["start"] <= f]
        lines = [("Regulations in force (system)", f_big, (255, 255, 255))]
        for r in active:
            sp = f" {r['speed']} km/h" if r["speed"] else ""
            lines.append((f"{r['sign']}{sp}  {names.get(r['sign'], '')}  -  "
                          f"{'still open' if r['end'] is None else 'until f' + str(r['end'])}", f_mid, (120, 230, 150)))
        if not active:
            lines.append(("none", f_mid, (200, 200, 200)))
        for r in rejected:
            lines.append((f"{r['sign']} rejected by the rules: {', '.join(r['abstain'])}", f_small, (190, 190, 190)))
        v = [s for fr, s in speed if fr <= f]
        lines.append((f"frame {f}/{n - 1}" + (f"   overlay speed {v[-1]:.0f} km/h" if v else ""), f_small, (220, 220, 220)))
        ph = 12 + sum(26 if fo is f_big else 22 for _, fo, _ in lines)
        pw = max(dr.textlength(t, font=fo) for t, fo, _ in lines) + 24
        dr.rectangle([10, 10, 10 + pw, 10 + ph], fill=(0, 0, 0, 160))
        y = 16
        for t, fo, col in lines:
            dr.text((22, y), t, font=fo, fill=col)
            y += 26 if fo is f_big else 22
        # bars
        y0 = H + 10
        dr.text((10, y0 - 4), clip.replace("rbv_test_", ""), font=f_small, fill=(200, 200, 200))
        for k, (who, r) in enumerate(rows):
            yy = y0 + 18 + k * BAR_H
            dr.text((10, yy), f"{who} {r['sign']}", font=f_small, fill=(230, 230, 230))
            dr.rectangle([x_of(0), yy + 4, x_of(n - 1), yy + 16], fill=(55, 60, 68))
            if r["start"] is None:
                continue
            s0 = min(max(r["start"], 0), n - 1)
            if who == "SYSTEM" and not r["ok"]:
                dr.rectangle([x_of(s0), yy + 4, x_of(n - 1), yy + 16], outline=GREY, width=1)
                continue
            if who == "LABEL" and r.get("not_passed"):
                dr.text((x_of(s0) - 70, yy), "not passed", font=f_small, fill=AMBER)
                continue
            e = n - 1 if r["end"] is None else min(r["end"], n - 1)
            dr.rectangle([x_of(s0), yy + 4, x_of(e), yy + 16], fill=GREEN if who == "SYSTEM" else BLUE)
            if r["end"] is not None:
                dr.line([x_of(e), yy + 1, x_of(e), yy + 19], fill=(255, 90, 90), width=3)
        for ev in gold["events"]:
            if ev.get("type") == "intersection" and ev.get("frame") is not None:
                dr.line([x_of(ev["frame"]), y0 + 14, x_of(ev["frame"]), Ht - 4], fill=AMBER, width=1)
        dr.line([x_of(f), y0 + 12, x_of(f), Ht - 2], fill=(255, 255, 255), width=2)
        proc.stdin.write(np.asarray(canvas).tobytes())
    cap.release()
    proc.stdin.close()
    proc.wait()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True, help="pipeline work root with <clip>/{tracks,zones,ir}.jsonl")
    ap.add_argument("--clips-dir", required=True, help="folder of <clip>/video.mp4")
    ap.add_argument("--labels", default=None, help="verdict-annotations/2 folder for the LABEL bars")
    ap.add_argument("--telemetry", default=None, help="read_telemetry.py output folder (overlay speed)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--clips", nargs="*", default=None, help="clip ids or 8-char prefixes (default: all)")
    ap.add_argument("--speed-mps", type=float, default=8.0, help="ego_s constant speed used by the run")
    ap.add_argument("--concat", default=None, help="also join all rendered clips into <out>/<name>")
    ap.add_argument("--no-road", action="store_true", help="skip the zone drawn on the road")
    ap.add_argument("--geo", default=None,
                    help="verdict-geo-maps output folder (geo/<clip>.npz, labels.json): zone on the carriageway anchored to "
                         "the road with visual odometry + metric depth, vehicles inside the zone, top-down inset")
    ap.add_argument("--roadmaps", default=None,
                    help="verdict-road-maps output (<clip>.npz): draw the zone on the segmented ego lane with metric depth "
                         "instead of the flat-road approximation")
    args = ap.parse_args()

    import imageio_ffmpeg

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    onto = load_ontology(project_paths()["ontology"])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    clips = sorted(p.name for p in Path(args.work).iterdir() if (p / "zones.jsonl").exists())
    if args.clips:
        clips = [c for c in clips if any(c == k or c.replace("rbv_test_", "").startswith(k) for k in args.clips)]
    done = []
    for clip in clips:
        video = Path(args.clips_dir) / clip / "video.mp4"
        fps = cv2.VideoCapture(str(video)).get(cv2.CAP_PROP_FPS) or 30.0
        data = load_clip(Path(args.work), clip, onto, fps, args.speed_mps)
        geo = None
        if args.geo and (Path(args.geo) / "geo" / f"{clip}.npz").exists():
            labels = {int(k): v for k, v in json.loads((Path(args.geo) / "labels.json").read_text(encoding="utf-8")).items()}
            spd = load_speed(Path(args.telemetry) if args.telemetry else None, clip)
            n_fr = int(cv2.VideoCapture(str(video)).get(cv2.CAP_PROP_FRAME_COUNT))
            one_way = any(t["cls"] == "One way street" for t in data["tracks"])
            geo = GeoClip(Path(args.geo) / "geo" / f"{clip}.npz", labels, video, ego_s(spd, n_fr, fps, args.speed_mps), fps,
                          one_way)
        render(clip, video, data, load_labels(Path(args.labels) if args.labels else None, clip),
               load_speed(Path(args.telemetry) if args.telemetry else None, clip), onto, out / f"{clip}.mp4", ffmpeg,
               road=not args.no_road, roadmap=load_roadmap(Path(args.roadmaps) if args.roadmaps else None, clip),
               geo=geo)
        done.append(out / f"{clip}.mp4")
        print("->", done[-1], flush=True)
    if args.concat and done:
        # clips differ in height (bar rows), so pad to the tallest before joining
        lst = out / "concat.txt"
        hs = [int(cv2.VideoCapture(str(p)).get(cv2.CAP_PROP_FRAME_HEIGHT)) for p in done]
        Hm = max(hs) // 2 * 2
        padded = []
        for p, h in zip(done, hs):
            q = out / f"_pad_{p.name}"
            subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(p), "-vf", f"pad={W_OUT}:{Hm}:0:0:color=0x181C22",
                            "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", str(q)], check=True)
            padded.append(q)
        lst.write_text("".join(f"file '{q.resolve().as_posix()}'\n" for q in padded), encoding="utf-8")
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                        str(out / args.concat)], check=True)
        for q in padded:
            q.unlink()
        lst.unlink()
        print("->", out / args.concat)


if __name__ == "__main__":
    main()
