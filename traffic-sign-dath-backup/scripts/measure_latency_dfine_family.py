"""
Single-image GPU latency for D-FINE-M / RT-DETRv4-M, comparable to how
export_preds_yolo.py times YOLO26-M (one image per forward call, first 3
warm-up calls excluded). Reuses the repo's own YAMLConfig + solver.eval()
to load the model + postprocessor + checkpoint exactly as train.py would.

Usage:
  python measure_latency_dfine_family.py --repo-dir detectors/D-FINE \\
    --config configs/dfine/dfine_hgnetv2_m_vntraffic.yml \\
    --checkpoint results/E1_detector_bakeoff/dfine_m/best_stg1.pth \\
    --img-dir data/vn_bbox_star092304/dataset/test/images \\
    --out results/E1_detector_bakeoff/dfine_m/test_latency_sec.json --n 100
"""
import argparse
import json
import os
import sys
import time

import torch

# torch-version-string patch, see scripts/patched_run.py's docstring for why
if "a0+" in torch.__version__:
    torch.__version__ = torch.__version__.split("a0+")[0]
import importlib.metadata as _im
_orig_version = _im.version
def _patched_version(name, *a, **kw):
    v = _orig_version(name, *a, **kw)
    return v.split("a0+")[0] if name == "torch" and "a0+" in v else v
_im.version = _patched_version

from PIL import Image
from torchvision import transforms as T

p = argparse.ArgumentParser()
p.add_argument("--repo-dir", required=True)
p.add_argument("--config", required=True)
p.add_argument("--checkpoint", required=True)
p.add_argument("--img-dir", required=True)
p.add_argument("--out", required=True)
p.add_argument("--n", type=int, default=100)
p.add_argument("--pkg", default="src", help="top-level package name: 'src' for D-FINE, 'engine' for RT-DETRv4")
args = p.parse_args()

ROOT = "/home/jovyan/work/traffic-sign-dath"
repo_dir = os.path.join(ROOT, args.repo_dir)
sys.path.insert(0, repo_dir)

import importlib
YAMLConfig = importlib.import_module(f"{args.pkg}.core").YAMLConfig
TASKS = importlib.import_module(f"{args.pkg}.solver").TASKS

cfg = YAMLConfig(
    os.path.join(repo_dir, args.config),
    resume=os.path.join(ROOT, args.checkpoint),
    device="cuda:0",
)
solver = TASKS[cfg.yaml_cfg["task"]](cfg)
solver.eval()  # BaseSolver.eval(): sets up model/postprocessor/checkpoint, NOT nn.Module eval mode
model = solver.model
model.eval()  # nn.Module eval mode -- without this the decoder still builds
              # its training-only denoising group and crashes on targets=None
postprocessor = solver.postprocessor
device = solver.device

transform = T.Compose([T.Resize((640, 640)), T.ToTensor()])
img_dir = os.path.join(ROOT, args.img_dir)
names = sorted(os.listdir(img_dir))[: args.n + 3]

times_sec = []
with torch.no_grad():
    for i, name in enumerate(names):
        im = Image.open(os.path.join(img_dir, name)).convert("RGB")
        w, h = im.size
        x = transform(im).unsqueeze(0).to(device)
        orig_size = torch.tensor([[w, h]], device=device)

        torch.cuda.synchronize()
        t0 = time.perf_counter()
        outputs = model(x)
        _ = postprocessor(outputs, orig_size)
        torch.cuda.synchronize()
        dt = time.perf_counter() - t0

        if i >= 3:  # skip warm-up
            times_sec.append(dt)

json.dump(times_sec, open(os.path.join(ROOT, args.out), "w"))
print(f"images: {len(times_sec)}  avg latency: {1000*sum(times_sec)/len(times_sec):.2f} ms  "
      f"FPS: {len(times_sec)/sum(times_sec):.1f}")
