"""Filter RoadBuddy (Zalo AI Challenge 2025, D2 candidate) down to clips that
contain a sign in the current ontology scope (ontology/entries/*.yaml).

Standalone data-curation utility, not part of the X1-X6 experiment pipeline
(experiments/) -- no rundir, no config.yaml. Runs the E1 checkpoint
(checkpoints/e1_yolo26m_best.pt) at a low, uniform fps over every clip and
keeps detections whose class maps to a known QCVN code via ontology/build.

RoadBuddy itself is not stored in the repo: point --data-root at wherever
you downloaded train/ + public_test/ (HF: OpenHay/zalo-ai-2025-*). Long term
this should live under data/00_raw/roadbuddy/ per data/README.md's layer
convention -- today it commonly sits as a sibling of the repo checkout.

License note (see docs/03_du_lieu.md): RoadBuddy is CC-BY-NC-4.0 -- research
use only, do not redistribute, do not use as VERDICT's test set. This script
writes video_path + detection metadata (ours) to results/, which is fine;
it deliberately does NOT copy question/answer text out of train.json /
public_test.json, since that subset redistribution would need its own
license review.

Usage:
    python -m verdict.ontology.compiler --ontology ontology --out ontology/build   # once, or after editing entries/
    python scripts/scope_filter_roadbuddy.py --data-root /path/to/roadbuddy --fps 4
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import cv2

from verdict.utils.config import REPO_ROOT

CONF_THRESH = 0.35
BATCH_SIZE = 16


def load_detector_map(ontology_build: Path) -> dict:
    with open(ontology_build / "class_map.csv", encoding="utf-8") as f:
        import csv
        return {row["detector_class"]: row["qcvn_code"] for row in csv.DictReader(f)}


def build_target_class_ids(model, detector_map: dict) -> dict:
    name_to_id = {name: idx for idx, name in model.names.items()}
    target_ids, missing = {}, []
    for cls_name, code in detector_map.items():
        if cls_name in name_to_id:
            target_ids[name_to_id[cls_name]] = code
        else:
            missing.append(cls_name)
    if missing:
        print(f"WARNING: {len(missing)} ontology class names not found in checkpoint: {missing}")
    return target_ids


def iter_sampled_frames(video_path: Path, sample_fps: float):
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, round(fps / sample_fps))
    idx = 0
    while True:
        if not cap.grab():
            break
        if idx % step == 0:
            ok, frame = cap.retrieve()
            if ok:
                yield idx, idx / fps, frame
        idx += 1
    cap.release()


def find_videos(data_root: Path):
    videos = []
    for split, subdir in [("train", "train/videos"), ("public_test", "public_test/videos")]:
        for p in sorted((data_root / subdir).glob("*.mp4")):
            videos.append((split, p))
    return videos


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", required=True, help="folder holding train/ and public_test/ (RoadBuddy)")
    ap.add_argument("--checkpoint", default=str(REPO_ROOT / "checkpoints" / "e1_yolo26m_best.pt"))
    ap.add_argument("--ontology-build", default=str(REPO_ROOT / "ontology" / "build"))
    ap.add_argument("--out", default=str(REPO_ROOT / "results" / "scope_filter_roadbuddy"))
    ap.add_argument("--fps", type=float, default=4.0)
    ap.add_argument("--device", default=0)
    args = ap.parse_args()

    from ultralytics import YOLO  # deferred: only needed when actually running

    data_root = Path(args.data_root)
    out_dir = Path(args.out)
    print(f"Loading model {args.checkpoint} ...")
    model = YOLO(args.checkpoint)
    detector_map = load_detector_map(Path(args.ontology_build))
    target_ids = build_target_class_ids(model, detector_map)
    print(f"Scope classes resolved in checkpoint: {len(target_ids)} / {len(detector_map)}")
    class_ids = list(target_ids.keys())

    videos = find_videos(data_root)
    print(f"Videos to scan: {len(videos)} (train + public_test) @ {args.fps}fps sampling")

    detections: dict = {}
    manifest: list = []
    t0 = time.time()

    for vi, (split, path) in enumerate(videos):
        rel_path = f"{split}/videos/{path.name}"
        batch_frames, batch_meta, hits = [], [], []

        def flush():
            if not batch_frames:
                return
            results = model.predict(batch_frames, conf=CONF_THRESH, classes=class_ids,
                                     verbose=False, device=args.device)
            for (fidx, t), r in zip(batch_meta, results):
                if r.boxes is None:
                    continue
                for b in r.boxes:
                    cls_id = int(b.cls.item())
                    hits.append({
                        "frame": fidx, "t": round(t, 2),
                        "class": model.names[cls_id], "code": target_ids[cls_id],
                        "conf": round(float(b.conf.item()), 3),
                        "bbox_xyxy": [round(x, 1) for x in b.xyxy[0].tolist()],
                    })
            batch_frames.clear()
            batch_meta.clear()

        for fidx, t, frame in iter_sampled_frames(path, args.fps):
            batch_frames.append(frame)
            batch_meta.append((fidx, t))
            if len(batch_frames) >= BATCH_SIZE:
                flush()
        flush()

        if hits:
            detections[rel_path] = hits
            codes = sorted(set(h["code"] for h in hits))
            manifest.append({"split": split, "video_path": rel_path, "matched_codes": codes,
                              "num_hits": len(hits), "best_conf": max(h["conf"] for h in hits)})

        if (vi + 1) % 50 == 0 or vi == len(videos) - 1:
            print(f"  [{vi+1}/{len(videos)}] {time.time()-t0:.0f}s elapsed, {len(manifest)} videos matched so far")

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "scope_detections.json").write_text(
        json.dumps(detections, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "scope_video_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nDone in {time.time()-t0:.0f}s. {len(manifest)}/{len(videos)} videos contain an in-scope sign.")
    by_code: dict = {}
    for row in manifest:
        for c in row["matched_codes"]:
            by_code[c] = by_code.get(c, 0) + 1
    for c, n in sorted(by_code.items(), key=lambda x: -x[1]):
        print(f"  {c}: {n} videos")
    print(f"\nOutput: {out_dir} (gitignored -- sync with scripts/sync_results.sh, log the summary in docs/02_nhat_ky_thi_nghiem.md)")
    print("Note: video_path + detections only -- does not copy train.json/public_test.json question text (CC-BY-NC-4.0, no redistribution).")


if __name__ == "__main__":
    main()
