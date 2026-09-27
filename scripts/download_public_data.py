"""Download the public datasets VERDICT uses into data/00_raw/ (idempotent).

    python scripts/download_public_data.py                    # all
    python scripts/download_public_data.py --only d1 roadbuddy_train

    d1               star092304/Traffic-sign-detection-VietNam (HF, 82 classes, YOLO)  -> E1 / X1, CC-BY-4.0
    roadbuddy_train  OpenHay/zalo-ai-2025-training-data-v2 (HF, 7 frames per clip)       CC-BY-NC-4.0
    roadbuddy_test   OpenHay/zalo-ai-2025-public-test-data-v2 (HF)                       CC-BY-NC-4.0

Needs `pip install huggingface_hub` (in the train env). Set HF_TOKEN if a dataset
is gated. After download, each folder gets a manifest.json; d1 also gets a
data.yaml pointing at the local copy (class names from the E1 config).
VNTS (Roboflow) needs an API key and is not downloaded here; see docs/03_du_lieu.md.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verdict.utils.config import load_yaml, project_paths  # noqa: E402

TARGETS = {
    "d1": ("star092304/Traffic-sign-detection-VietNam", "vn_bbox_star092304", "CC-BY-4.0"),
    "roadbuddy_train": ("OpenHay/zalo-ai-2025-training-data-v2", "roadbuddy_train", "CC-BY-NC-4.0"),
    "roadbuddy_test": ("OpenHay/zalo-ai-2025-public-test-data-v2", "roadbuddy_test", "CC-BY-NC-4.0"),
}
E1_NAMES = ROOT / "traffic-sign-dath-backup" / "configs" / "vn_bbox_data.yaml"


def extract_zips(folder: Path) -> None:
    for z in folder.rglob("*.zip"):
        marker = z.with_suffix(".extracted")
        if marker.exists():
            continue
        print(f"  extracting {z.name}")
        with zipfile.ZipFile(z) as f:
            f.extractall(z.parent)
        marker.touch()


def write_d1_yaml(folder: Path) -> Path:
    """Find the dir holding train/images and write data.yaml for ultralytics."""
    cands = [p.parent for p in folder.rglob("train") if (p / "images").is_dir()]
    if not cands:
        raise SystemExit(f"could not find train/images under {folder}")
    base = sorted(cands, key=lambda p: len(p.parts))[0]
    names = load_yaml(E1_NAMES)["names"]
    splits = {s: f"{s}/images" for s in ("train", "val", "test") if (base / s / "images").is_dir()}
    lines = [f"path: {base.resolve().as_posix()}"] + [f"{k}: {v}" for k, v in splits.items()] + ["names:"]
    lines += [f"  {k}: {v}" for k, v in sorted(names.items())]
    out = folder / "data.yaml"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", choices=sorted(TARGETS), default=sorted(TARGETS))
    args = ap.parse_args()

    from huggingface_hub import snapshot_download

    raw = project_paths()["data"] / "00_raw"
    raw.mkdir(parents=True, exist_ok=True)
    for key in args.only:
        repo, name, lic = TARGETS[key]
        dst = raw / name
        print(f"=== {key}: {repo} -> {dst}")
        snapshot_download(repo_id=repo, repo_type="dataset", local_dir=str(dst))
        extract_zips(dst)
        extra = {}
        if key == "d1":
            extra["data_yaml"] = str(write_d1_yaml(dst))
            print(f"  data.yaml -> {extra['data_yaml']}")
        manifest = {"dataset_id": key, "source": f"https://huggingface.co/datasets/{repo}", "license": lic,
                    "downloaded": dt.date.today().isoformat(), **extra}
        (dst / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("done")


if __name__ == "__main__":
    main()
