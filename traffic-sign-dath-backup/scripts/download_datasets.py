"""
Download datasets for the traffic-sign-dath experiment roadmap (E1-E4).
Run inside the project venv on the MIG server.

Datasets:
  1. star092304/Traffic-sign-detection-VietNam (HF)  -> E1 detector bake-off (YOLO format zip)
  2. OpenHay/zalo-ai-2025-training-data-v2 (HF)       -> E2-E4 "RoadBuddy" train (7-frame VQA clips)
  3. OpenHay/zalo-ai-2025-public-test-data-v2 (HF)    -> E2-E4 "RoadBuddy" test
"""
import os
from pathlib import Path
from huggingface_hub import snapshot_download

ROOT = Path(os.environ.get("DATH_ROOT", "/home/jovyan/work/traffic-sign-dath"))
DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)

TARGETS = [
    ("star092304/Traffic-sign-detection-VietNam", DATA / "vn_bbox_star092304", "dataset"),
    ("OpenHay/zalo-ai-2025-training-data-v2", DATA / "roadbuddy_train", "dataset"),
    ("OpenHay/zalo-ai-2025-public-test-data-v2", DATA / "roadbuddy_test", "dataset"),
]

for repo_id, local_dir, repo_type in TARGETS:
    print(f"\n=== Downloading {repo_id} -> {local_dir} ===")
    local_dir.mkdir(parents=True, exist_ok=True)
    path = snapshot_download(repo_id=repo_id, repo_type=repo_type, local_dir=str(local_dir))
    print(f"Done: {path}")

print("\nAll downloads finished.")
