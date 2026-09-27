"""X2: VietOCR + grammar on the D3 crops -> CER and value accuracy."""
from __future__ import annotations

import argparse
import json

from verdict.eval.metrics import cer
from verdict.perception.ocr import VietOcrRecognizer, recognize
from verdict.perception.ocr_grammar import parse
from verdict.utils.config import REPO_ROOT, load_yaml
from verdict.utils.jsonl import read_jsonl
from verdict.utils.rundir import start_run


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(REPO_ROOT / "configs/experiments/x2_ocr.yaml"))
    ap.add_argument("--run-name", default=None)
    ap.add_argument("--device", default="cuda:0")
    args = ap.parse_args()

    cfg = load_yaml(args.config)
    labels_dir = REPO_ROOT / cfg["eval_set"]
    rows = read_jsonl(labels_dir / "labels.jsonl")
    run = start_run("x2_ocr", cfg, args.run_name)

    import cv2

    rec = VietOcrRecognizer(cfg["vietocr_config"], args.device)
    cers, value_ok, unknown = [], 0, 0
    for r in rows:
        lines = recognize(cv2.imread(str(labels_dir / r["crop"])), rec)
        cers.append(cer(" ".join(lines), r["text"]))
        got, want = parse(r["supp_code"], lines), parse(r["supp_code"], [r["text"]])
        value_ok += got == want
        unknown += got.get("status") == "unknown"
    n = max(len(rows), 1)
    metrics = {"n": len(rows), "cer": sum(cers) / n, "value_acc": value_ok / n, "unknown_rate": unknown / n}
    (run / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(metrics)


if __name__ == "__main__":
    main()
