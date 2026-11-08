"""Read the dashcam's own overlay (speed, clock, GPS) and integrate distance (step 1, telemetry).

    python scripts/read_telemetry.py data/subset_for_test/videos --out results/telemetry/subset_for_test
    python scripts/read_telemetry.py data/subset_for_test/videos --fps 2 --band 0.88

For every <clip>/video.mp4: OCR the bottom band of the frame `--fps` times per second (RapidOCR, the
ONNX build of PP-OCR, CPU), parse clock HH:MM:SS, speed NN KM/H and GPS N/E, drop implausible values,
then
    s_speed  = trapezoid integral of speed over the video timestamps (the M1 distance, design spec section 2)
    s_gps    = haversine length of the GPS track printed on the overlay (reference only: M1 never uses GPS)
Writes <out>/<clip>.csv (one row per sample) and <out>/report.md (read rates, s_speed vs s_gps per clip).
Known overlay formats: 'S720 13/10/2025 15:03:18 10KM/H E:106.70623 N:10.78243' (VIETMAP S720) and
'04-10-2025 14:21:28 N10.728960 E106.708895 0KM/H'. The band is a fixed bottom strip for now; locating
the overlay from per-pixel variance (design spec section 2) is still to do.
"""
from __future__ import annotations

import argparse
import csv
import math
import re
from pathlib import Path
from typing import Dict, List, Optional

import cv2

CLOCK = re.compile(r"(\d{2}):(\d{2}):(\d{2})")
SPEED = re.compile(r"(\d{1,3})\s*KM\s*/?\s*H", re.I)
LAT = re.compile(r"N\s*:?\s*(\d{1,2}\.\d{4,})")
LON = re.compile(r"E\s*:?\s*(\d{2,3}\.\d{4,})")
MAX_KMH, MAX_ACCEL_KMH_S, MAX_GPS_MPS = 150, 15, 50


def numeric_fix(text: str) -> str:
    """OCR reads 0 as O inside numbers (e.g. 'N1O.728962'); fix O/o between or next to digits."""
    return re.sub(r"(?<=[\d.])[Oo]|[Oo](?=[\d.])", "0", text)


def parse(text: str) -> Dict[str, Optional[float]]:
    t = numeric_fix(text)
    out: Dict[str, Optional[float]] = {"clock_s": None, "speed_kmh": None, "lat": None, "lon": None}
    if m := CLOCK.search(t):
        h, mi, s = map(int, m.groups())
        if h < 24 and mi < 60 and s < 60:
            out["clock_s"] = h * 3600 + mi * 60 + s
    if m := SPEED.search(t):
        out["speed_kmh"] = float(m.group(1))
    if m := LAT.search(t):
        out["lat"] = float(m.group(1))
    if m := LON.search(t):
        out["lon"] = float(m.group(1))
    return out


def haversine_m(a, b) -> float:
    (la1, lo1), (la2, lo2) = a, b
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def read_clip(video: Path, ocr, fps: float, band: float) -> List[Dict]:
    cap = cv2.VideoCapture(str(video))
    vfps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    step = max(1, round(vfps / fps))
    rows = []
    for f in range(0, n, step):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, img = cap.read()
        if not ok:
            break
        t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0 or f / vfps
        res, _ = ocr(img[int(img.shape[0] * band):])
        text = " ".join(r[1] for r in res) if res else ""
        rows.append({"frame": f, "t": round(t, 3), "text": text, **parse(text)})
    cap.release()
    return rows


def clean(rows: List[Dict]) -> List[Dict]:
    """Plausibility filters (design spec section 2): range, acceleration, monotone clock, GPS jumps."""
    prev_v = prev_c = prev_g = None
    for r in rows:
        v = r["speed_kmh"]
        if v is not None and (v > MAX_KMH or (prev_v and abs(v - prev_v[1]) > MAX_ACCEL_KMH_S * max(r["t"] - prev_v[0], 1.0))):
            r["speed_kmh"] = None
        if r["speed_kmh"] is not None:
            prev_v = (r["t"], r["speed_kmh"])
        c = r["clock_s"]
        if c is not None and prev_c and not (0 <= c - prev_c[1] <= (r["t"] - prev_c[0]) + 2):
            r["clock_s"] = None
        if r["clock_s"] is not None:
            prev_c = (r["t"], r["clock_s"])
        if r["lat"] is not None and r["lon"] is not None:
            g = (r["lat"], r["lon"])
            if prev_g and haversine_m(prev_g[1], g) > MAX_GPS_MPS * max(r["t"] - prev_g[0], 1.0):
                r["lat"] = r["lon"] = None
            else:
                prev_g = (r["t"], g)
        else:
            r["lat"] = r["lon"] = None
    return rows


def gps_window(rows: List[Dict]):
    ts = [r["t"] for r in rows if r["lat"] is not None]
    return (ts[0], ts[-1]) if len(ts) >= 2 else None


def s_speed(rows: List[Dict], window=None) -> Optional[float]:
    """Distance from the overlay speed; with `window` = (t0, t1), only over that span (to compare with GPS)."""
    pts = [(r["t"], r["speed_kmh"] / 3.6) for r in rows if r["speed_kmh"] is not None
           and (window is None or window[0] <= r["t"] <= window[1])]
    if len(pts) < 2:
        return None
    return sum((t2 - t1) * (v1 + v2) / 2 for (t1, v1), (t2, v2) in zip(pts, pts[1:]))


def s_gps(rows: List[Dict]) -> Optional[float]:
    fixes = []
    for r in rows:
        if r["lat"] is not None and (not fixes or fixes[-1] != (r["lat"], r["lon"])):
            fixes.append((r["lat"], r["lon"]))
    if len(fixes) < 2:
        return None
    return sum(haversine_m(a, b) for a, b in zip(fixes, fixes[1:]))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips_dir", help="folder of <clip>/video.mp4")
    ap.add_argument("--out", required=True)
    ap.add_argument("--fps", type=float, default=2.0, help="OCR samples per second of video")
    ap.add_argument("--band", type=float, default=0.88, help="OCR the frame below this fraction of its height")
    ap.add_argument("--reuse", action="store_true", help="recompute the report from <out>/<clip>.csv, no OCR")
    args = ap.parse_args()

    ocr = None
    if not args.reuse:
        from rapidocr_onnxruntime import RapidOCR
        ocr = RapidOCR()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    lines = ["# Dashcam overlay telemetry", "",
             f"RapidOCR on the bottom {round((1 - args.band) * 100)}% of the frame, {args.fps} samples/s. "
             "s_speed = integral of the overlay speed over video time (what M1 uses); s_gps = length of the overlay "
             "GPS track (reference only). The error compares s_speed over the span between the first and last GPS "
             "fix read with s_gps over the same span, and is shown only when s_gps >= 20 m.", "",
             "| Clip | Samples | Speed read | Clock read | GPS read | s_speed whole clip (m) | s_speed GPS span (m) | "
             "s_gps (m) | Error |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    errs = []
    for clip in sorted(p for p in Path(args.clips_dir).iterdir() if (p / "video.mp4").exists()):
        if args.reuse:
            num = lambda v: None if v in ("", None) else float(v)  # noqa: E731
            rows = [{**r, **{k: num(r[k]) for k in ("t", "clock_s", "speed_kmh", "lat", "lon")}}
                    for r in csv.DictReader((out / f"{clip.name}.csv").open(encoding="utf-8"))]
        else:
            rows = clean(read_clip(clip / "video.mp4", ocr, args.fps, args.band))
            with (out / f"{clip.name}.csv").open("w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
        n = len(rows)
        rate = lambda k: f"{sum(r[k] is not None for r in rows)}/{n}"  # noqa: E731
        sv, sg, win = s_speed(rows), s_gps(rows), gps_window(rows)
        sw = s_speed(rows, win) if win else None
        err = (sw - sg) / sg if sw is not None and sg and sg >= 20 else None
        if err is not None:
            errs.append(err)
        lines.append(f"| {clip.name} | {n} | {rate('speed_kmh')} | {rate('clock_s')} | {rate('lat')} | "
                     f"{'-' if sv is None else f'{sv:.1f}'} | {'-' if sw is None else f'{sw:.1f}'} | "
                     f"{'-' if sg is None else f'{sg:.1f}'} | {'-' if err is None else f'{err:+.0%}'} |")
        print(lines[-1], flush=True)
    if errs:
        absr = sorted(abs(e) for e in errs)
        lines[3:3] = [f"**Distance error over {len(errs)} clips with s_gps >= 20 m: median |error| "
                      f"{absr[len(absr) // 2]:.0%}, mean signed error {sum(errs) / len(errs):+.0%}.**", ""]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("->", out / "report.md")


if __name__ == "__main__":
    main()
