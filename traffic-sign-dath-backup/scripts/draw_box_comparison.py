"""
Visual box-comparison: run YOLO26-M, RT-DETRv4-M, RF-DETR-M on a handful of
test images and compose a per-image side-by-side panel (GT + 3 model
predictions) for the E1 report.
"""
import json
import sys
from pathlib import Path

import torch
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/home/jovyan/work/traffic-sign-dath")
TEST_IMG_DIR = ROOT / "data/vn_bbox_star092304/dataset/test/images"
TEST_JSON = ROOT / "data/vn_bbox_star092304/coco/instances_test.json"
CLASS_NAMES = json.load(open(ROOT / "data/vn_bbox_star092304/class_names.json"))
OUT_DIR = ROOT / "results/E1_detector_bakeoff/box_comparisons"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SELECTED = ["2683.jpg", "2898.jpg", "1026.jpg", "2669.jpg", "0583.jpg"]
CONF_THRESH = 0.4

PANEL_COLOR = {
    "Ground Truth": (255, 255, 255),
    "YOLO26-M": (245, 180, 0),
    "RT-DETRv4-M": (62, 207, 142),
    "RF-DETR-M": (255, 90, 90),
}

_MPL_FONTS = "/usr/local/lib/python3.10/dist-packages/matplotlib/mpl-data/fonts/ttf"
try:
    FONT = ImageFont.truetype(f"{_MPL_FONTS}/DejaVuSans-Bold.ttf", 16)
    FONT_SMALL = ImageFont.truetype(f"{_MPL_FONTS}/DejaVuSans.ttf", 13)
except Exception:
    FONT = ImageFont.load_default()
    FONT_SMALL = FONT


def draw_panel(img, boxes, title, color):
    """boxes: list of (x1,y1,x2,y2,label,score_or_None) in xyxy absolute."""
    im = img.copy()
    draw = ImageDraw.Draw(im)
    for x1, y1, x2, y2, label, score in boxes:
        draw.rectangle([x1, y1, x2, y2], outline=color, width=3)
        text = label if score is None else f"{label} {score:.2f}"
        tw = draw.textlength(text, font=FONT_SMALL)
        draw.rectangle([x1, max(0, y1 - 18), x1 + tw + 6, y1], fill=color)
        draw.text((x1 + 3, max(0, y1 - 17)), text, fill=(10, 10, 10), font=FONT_SMALL)
    banner_h = 28
    banner = Image.new("RGB", (im.width, banner_h), color)
    bd = ImageDraw.Draw(banner)
    bd.text((8, 5), title, fill=(10, 10, 10), font=FONT)
    out = Image.new("RGB", (im.width, im.height + banner_h))
    out.paste(banner, (0, 0))
    out.paste(im, (0, banner_h))
    return out


def compose_row(panels, gap=6):
    h = max(p.height for p in panels)
    w = sum(p.width for p in panels) + gap * (len(panels) - 1)
    row = Image.new("RGB", (w, h), (20, 20, 20))
    x = 0
    for p in panels:
        row.paste(p, (x, 0))
        x += p.width + gap
    return row


gt = json.load(open(TEST_JSON))
img_id_by_name = {im["file_name"]: im["id"] for im in gt["images"]}
gt_by_img = {}
for a in gt["annotations"]:
    gt_by_img.setdefault(a["image_id"], []).append(a)


def gt_boxes_for(fname):
    img_id = img_id_by_name[fname]
    out = []
    for a in gt_by_img.get(img_id, []):
        x, y, w, h = a["bbox"]
        out.append((x, y, x + w, y + h, CLASS_NAMES[str(a["category_id"])], None))
    return out


# ---------- YOLO26-M ----------
from ultralytics import YOLO

yolo = YOLO(str(ROOT / "results/E1_detector_bakeoff/yolo26m/weights/best.pt"))
yolo_boxes = {}
for fname in SELECTED:
    r = yolo.predict(str(TEST_IMG_DIR / fname), imgsz=640, conf=CONF_THRESH, device=0, verbose=False)[0]
    boxes = []
    for b in r.boxes:
        x1, y1, x2, y2 = b.xyxy[0].tolist()
        cid = int(b.cls[0].item())
        boxes.append((x1, y1, x2, y2, CLASS_NAMES[str(cid)], float(b.conf[0].item())))
    yolo_boxes[fname] = boxes
del yolo
torch.cuda.empty_cache()

# ---------- RT-DETRv4-M ----------
sys.path.insert(0, str(ROOT / "detectors/RT-DETRv4"))
import importlib

YAMLConfig = importlib.import_module("engine.core").YAMLConfig
TASKS = importlib.import_module("engine.solver").TASKS
from torchvision import transforms as T

cfg = YAMLConfig(
    str(ROOT / "detectors/RT-DETRv4/configs/rtv4/rtv4_hgnetv2_m_vntraffic.yml"),
    resume=str(ROOT / "results/E1_detector_bakeoff/rtdetrv4_m/best_stg1.pth"),
    device="cuda:0",
)
solver = TASKS[cfg.yaml_cfg["task"]](cfg)
solver.eval()
rtv4_model = solver.model
rtv4_model.eval()
rtv4_post = solver.postprocessor
transform = T.Compose([T.Resize((640, 640)), T.ToTensor()])

rtv4_boxes = {}
with torch.no_grad():
    for fname in SELECTED:
        im = Image.open(TEST_IMG_DIR / fname).convert("RGB")
        w, h = im.size
        x = transform(im).unsqueeze(0).to("cuda:0")
        orig_size = torch.tensor([[w, h]], device="cuda:0")
        outputs = rtv4_model(x)
        results = rtv4_post(outputs, orig_size)[0]
        boxes = []
        for box, score, label in zip(results["boxes"], results["scores"], results["labels"]):
            if score.item() < CONF_THRESH:
                continue
            x1, y1, x2, y2 = box.tolist()
            boxes.append((x1, y1, x2, y2, CLASS_NAMES[str(int(label.item()))], float(score.item())))
        rtv4_boxes[fname] = boxes
del rtv4_model, solver
torch.cuda.empty_cache()

# ---------- RF-DETR-M ----------
from rfdetr import RFDETR

rf_model = RFDETR.from_checkpoint(
    str(ROOT / "results/E1_detector_bakeoff/rfdetr_m/checkpoint_best_ema.pth"), trust_checkpoint=True
)
rf_boxes = {}
for fname in SELECTED:
    det = rf_model.predict(str(TEST_IMG_DIR / fname), threshold=CONF_THRESH)
    boxes = []
    for xyxy, score, cls_id in zip(det.xyxy, det.confidence, det.class_id):
        x1, y1, x2, y2 = [float(v) for v in xyxy]
        boxes.append((x1, y1, x2, y2, CLASS_NAMES[str(int(cls_id))], float(score)))
    rf_boxes[fname] = boxes

# ---------- Compose ----------
for fname in SELECTED:
    img = Image.open(TEST_IMG_DIR / fname).convert("RGB")
    panels = [
        draw_panel(img, gt_boxes_for(fname), "Ground Truth", PANEL_COLOR["Ground Truth"]),
        draw_panel(img, yolo_boxes[fname], "YOLO26-M", PANEL_COLOR["YOLO26-M"]),
        draw_panel(img, rtv4_boxes[fname], "RT-DETRv4-M", PANEL_COLOR["RT-DETRv4-M"]),
        draw_panel(img, rf_boxes[fname], "RF-DETR-M", PANEL_COLOR["RF-DETR-M"]),
    ]
    row = compose_row(panels)
    out_path = OUT_DIR / f"compare_{fname}"
    row.save(out_path, quality=90)
    print("saved", out_path)

print("Done.")
