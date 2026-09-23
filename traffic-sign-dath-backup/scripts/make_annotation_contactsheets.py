"""
Build annotation material for the E3/E4 "100-200 clip" gold-label task:
sample N RoadBuddy clips, and for each, render a labeled 7-frame contact
sheet (one compact JPEG per clip) plus a manifest with the question text,
so a human can quickly pick the anchor frame per clip in a lightweight UI.
"""
import json
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/home/jovyan/work/traffic-sign-dath/data/roadbuddy_train")
OUT_DIR = Path("/home/jovyan/work/traffic-sign-dath/temporal/annotation_contactsheets")
OUT_DIR.mkdir(parents=True, exist_ok=True)

N_SAMPLES = 150
SEED = 42

THUMB_W, THUMB_H = 220, 165
PAD = 4
LABEL_H = 20

data = json.load(open(ROOT / "qwen3vl_train_v2.json", encoding="utf-8"))
random.seed(SEED)
sample = random.sample(data, N_SAMPLES)

manifest = []
for item in sample:
    clip_id = item["id"]
    frames = item["image"]  # list of 7 relative paths
    conv = item["conversations"]
    question_block = conv[0]["value"]
    # question text lives after the "# QUESTION TO ANALYZE" marker
    q = question_block.split("# QUESTION TO ANALYZE")[-1].strip()
    q = q.replace("\n\n", "\n").strip()

    sheet_w = 4 * (THUMB_W + PAD) + PAD
    sheet_h = 2 * (THUMB_H + LABEL_H + PAD) + PAD
    sheet = Image.new("RGB", (sheet_w, sheet_h), (30, 30, 30))
    draw = ImageDraw.Draw(sheet)

    for i, rel_path in enumerate(frames):
        img_path = ROOT / rel_path
        try:
            im = Image.open(img_path).convert("RGB").resize((THUMB_W, THUMB_H))
        except FileNotFoundError:
            im = Image.new("RGB", (THUMB_W, THUMB_H), (80, 0, 0))
        col, row = i % 4, i // 4
        x = PAD + col * (THUMB_W + PAD)
        y = PAD + row * (THUMB_H + LABEL_H + PAD)
        sheet.paste(im, (x, y))
        draw.rectangle([x, y, x + THUMB_W, y + THUMB_H], outline=(255, 255, 0), width=2)
        draw.text((x + 4, y + THUMB_H + 2), f"frame {i}", fill=(255, 255, 0))

    out_name = f"{clip_id}.jpg"
    sheet.save(OUT_DIR / out_name, quality=80)

    manifest.append({
        "clip_id": clip_id,
        "question": q,
        "contact_sheet": out_name,
        "num_frames": len(frames),
    })

with open(OUT_DIR / "manifest.json", "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

print(f"Wrote {len(manifest)} contact sheets + manifest to {OUT_DIR}")
