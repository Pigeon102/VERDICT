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


def render(clip: str, video: Path, data: Dict, gold: Dict, speed: List, onto, out: Path, ffmpeg: str,
           road: bool = True) -> None:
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
    x_of = lambda f: int(140 + (W_OUT - 160) * f / max(1, n - 1))  # noqa: E731
    for f in range(n):
        ok, img = cap.read()
        if not ok:
            break
        img = cv2.resize(img, (W_OUT, H))
        canvas = Image.new("RGB", (W_OUT, Ht), (24, 28, 34))
        canvas.paste(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)), (0, 0))
        dr = ImageDraw.Draw(canvas, "RGBA")
        # zone on the road: distances ahead from the overlay-speed s axis (approximate flat-road projection)
        cam_near = max(1.5, 1.3 * 0.35 * W_OUT / max(hood - vp[1], 1))   # distance seen at the bonnet edge
        for r in [r for r in sys_regs if road and r["ok"] and r["start"] is not None]:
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
    ap.add_argument("--no-road", action="store_true", help="skip the approximate zone band drawn on the road")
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
        render(clip, video, data, load_labels(Path(args.labels) if args.labels else None, clip),
               load_speed(Path(args.telemetry) if args.telemetry else None, clip), onto, out / f"{clip}.mp4", ffmpeg,
               road=not args.no_road)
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
