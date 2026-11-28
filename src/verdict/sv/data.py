"""Dataset access shared by the streetview experiments: chain index for any dataset config.

Datasets (configs/datasets/): streetview.yaml (main set, splits in streetview_splits.yaml) and roadbuddy24.yaml
(24 RoadBuddy clips with zone labels, train only). Video metadata is cached next to the dataset's results.
"""
from __future__ import annotations

import json
import os
from typing import Dict, Tuple

from verdict.eval import streetview as sv

DATASETS = {
    "streetview": {"config": "configs/datasets/streetview.yaml", "meta": "results/streetview/bench/video_meta.json",
                   "labels": "labels/streetview_v3/annotations", "pattern": "MOVI*.json",
                   "dets": "results/streetview/dets_gpu", "seg": "results/streetview/seg_out/out/seg",
                   "frames": "results/verdict/frames_2fps"},
    "rb": {"config": "configs/datasets/roadbuddy24.yaml", "meta": "results/verdict/rb/video_meta.json",
           "labels": "data/roadbuddy24/labels", "pattern": "rbv_*.json",
           "dets": "results/verdict/rb/dets", "seg": "results/verdict/rb/seg", "frames": "results/verdict/rb/frames_2fps"},
}


def index_for(name: str):
    """-> (cfg, index {clip: ClipPos}, chain_len {chain: seconds}) for a dataset name in DATASETS."""
    d = DATASETS[name]
    cfg = sv.load_config(d["config"])
    if os.path.exists(d["meta"]):
        meta = {k: tuple(v) for k, v in json.load(open(d["meta"])).items()}
    else:
        meta = sv.probe_videos(cfg)
        os.makedirs(os.path.dirname(d["meta"]), exist_ok=True)
        json.dump(meta, open(d["meta"], "w"), indent=0)
    idx, tot = sv.build_index(cfg, meta)
    return cfg, idx, tot
