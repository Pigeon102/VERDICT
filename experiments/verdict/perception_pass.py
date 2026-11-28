"""P3: pass-point estimator (experiments/verdict/PLAN.md §4). pass = last frame the sign track is seen + offset.

The offset is fitted on TRAIN only (human pass frames, pass_source == "human"); error reported on val and test.
A track is matched to a label as in scripts/streetview_tracks_vs_labels.py (same family, between first sighting - slack
and pass + slack, highest score).

    python experiments/verdict/perception_pass.py      # -> results/verdict/perception/pass.json
"""
from __future__ import annotations

import json
import os
import statistics
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import yaml  # noqa: E402

from streetview_tracks_vs_labels import build_tracks  # noqa: E402
from verdict.eval.verdict_metrics import family  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402

SCOPE = ("P.130", "P.131a", "P.127", "P.102")
SLACK = 50


def rows(dets="results/streetview/dets_gpu", labels="labels/streetview_v3/annotations"):
    cmap = load_ontology("ontology").class_map()
    out = []
    for f in sorted(os.listdir(labels)):
        clip = f[:-5]
        df = os.path.join(dets, clip + ".jsonl")
        if not os.path.exists(df):
            continue
        tracks = [t for t in build_tracks(df, cmap) if t["code"] in SCOPE]
        for r in json.load(open(os.path.join(labels, f), encoding="utf-8"))["regulations"]:
            if (r.get("review") or {}).get("decision", "keep") != "keep" or r["sign"] not in SCOPE:
                continue
            if r.get("pass_source") != "human":
                continue
            p = r["frame_start"]
            lo = min(x for x in (r.get("sign_frame_first_det"), r["sign_frame"]) if x is not None) - SLACK
            same = [t for t in tracks if family(t["code"]) == family(r["sign"]) and t["last"] >= lo
                    and t["first"] <= p + SLACK]
            if not same:
                continue
            best = max(same, key=lambda t: t["score"])
            out.append({"clip": clip, "id": r["id"], "sign": r["sign"], "human_pass": p, "last_seen": best["last"],
                        "gap": p - best["last"]})
    return out


def main():
    splits = yaml.safe_load(open("configs/datasets/streetview_splits.yaml"))
    split_of = {c: s for s in splits for c in splits[s]}
    R = rows()
    for r in R:
        r["split"] = split_of[r["clip"]]
    train = [r["gap"] for r in R if r["split"] == "train"]
    offset = round(statistics.median(train))
    res = {"offset_frames_fit_on_train": offset, "n_train": len(train)}
    for s in ("train", "val", "test"):
        e = [abs(r["gap"] - offset) for r in R if r["split"] == s]
        res[s] = {"n": len(e), "median_abs_err_frames": statistics.median(e) if e else None,
                  "within_25": sum(x <= 25 for x in e), "within_15": sum(x <= 15 for x in e)}
    os.makedirs("results/verdict/perception", exist_ok=True)
    json.dump({"summary": res, "rows": R}, open("results/verdict/perception/pass.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
