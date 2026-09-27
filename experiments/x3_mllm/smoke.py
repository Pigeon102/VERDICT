"""MLLM smoke test (week 2): can a served model turn our evidence packets into valid Regulatory IRs?

    # packets from pipeline work dirs (run `verdict-run --preset packets` on RoadBuddy first)
    python experiments/x3_mllm/smoke.py --model Qwen/Qwen2.5-VL-7B-Instruct --work-glob "results/work/rb_*" --limit 30

    # no data yet: built-in synthetic packets (text only), just to check the server and the schema
    python experiments/x3_mllm/smoke.py --model Qwen/Qwen2.5-VL-3B-Instruct --synthetic

Per packet it records: JSON parsed, IR schema ok, validator ok, sign = detector top-1 (proxy for
"read the sign right"), termination chosen, condition read from supplements, latency.
Writes results/x3_mllm/smoke_<model>/{config.yaml, commit.txt, predictions.jsonl, metrics.json, report.md}.
Needs only the verdict package + a running OpenAI-compatible server (vLLM); no GPU in this process.
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import statistics
import time
import urllib.error
from pathlib import Path
from typing import Dict, List, Tuple

from verdict.mllm.client import chat
from verdict.mllm.parse import extract_json
from verdict.mllm.prompts import messages
from verdict.ontology.compiler import build as build_ontology
from verdict.ontology.loader import load_ontology
from verdict.packet.builder import build as build_packet
from verdict.schemas.ir import IRFormatError, RegulatoryIR
from verdict.schemas.packet import EvidencePacket, SceneObservationGraph
from verdict.utils.config import REPO_ROOT, pipeline_config, project_paths
from verdict.utils.jsonl import write_jsonl
from verdict.utils.rundir import start_run
from verdict.validator.validate import validate


def synthetic_graphs() -> List[Tuple[str, SceneObservationGraph]]:
    """Three hand-made scenes (no images) covering intersection end, end sign and open zone."""
    out = []
    for i, (code, sub, events) in enumerate([
        ("P.123a", ("S.508", ["6h-22h"], {"status": "ok", "from": "06:00", "to": "22:00"}),
         [("intersection", 180.0, 0.9), ("DP.135", 250.0, 0.95)]),
        ("P.127", ("S.501", ["500 m"], {"status": "ok", "distance_m": 500.0}),
         [("DP.135", 420.0, 0.92), ("video_end", 700.0, 1.0)]),
        ("P.123a", None, [("video_end", 300.0, 1.0)]),
    ]):
        g = SceneObservationGraph()
        g.add_node("S1", "sign", s=100.0, crops=[], codes=[[code, 0.9], ["P.123b", 0.05]])
        if sub:
            g.add_node("SUB2", "supplement", code=sub[0], lines=sub[1], parsed=sub[2], crops=[])
            g.add_edge("S1", "has_subsign", "SUB2")
        for k, (t, s, c) in enumerate(events, 1):
            g.add_node(f"E{k}", "event", type=t, s=s, conf=c, crop=None, attrs={})
            g.add_edge("S1", "before", f"E{k}")
        out.append((f"synthetic_{i}", g))
    return out


def load_graphs(work_glob: str) -> List[Tuple[str, SceneObservationGraph]]:
    graphs = []
    for d in sorted(glob.glob(work_glob)):
        f = Path(d) / "scene_graph.json"
        if f.exists():
            data = json.loads(f.read_text(encoding="utf-8"))
            g = SceneObservationGraph(nodes=data["nodes"], edges=[tuple(e) for e in data["edges"]])
            graphs.append((Path(d).name, g))
    return graphs


def evaluate(p: EvidencePacket, raw: str, onto) -> Dict:
    row: Dict = {"json_ok": False, "ir_ok": False, "valid": False}
    try:
        data = extract_json(raw)
        row["json_ok"] = True
        ir = RegulatoryIR.from_dict(data)
        row["ir_ok"] = True
    except IRFormatError as e:
        row["error"] = str(e)
        return row
    res = validate(ir, p, onto)
    top1 = (p.sign_group or {}).get("main", {}).get("codes", [{}])
    row.update(valid=res.ok, issues=res.codes(), sign=ir.sign, end_event=ir.end_event,
               end_type=ir.termination.get("type"), condition=ir.condition, evidence=ir.evidence,
               sign_is_top1=bool(top1) and ir.sign == top1[0].get("code"))
    return row


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, help="model name as served by vLLM")
    ap.add_argument("--endpoint", default=None, help="default: mllm.endpoint in configs/pipeline.yaml")
    ap.add_argument("--work-glob", default=None, help="pipeline work dirs with scene_graph.json")
    ap.add_argument("--synthetic", action="store_true", help="use built-in text-only scenes")
    ap.add_argument("--variants", nargs="*", default=["I2", "I4"])
    ap.add_argument("--limit", type=int, default=30, help="max packets per variant")
    ap.add_argument("--schema-mode", default=None, help="response_format | guided_json | none")
    ap.add_argument("--run-name", default=None)
    ap.add_argument("--results-root", default=None, help="default: results/")
    args = ap.parse_args()

    cfg = pipeline_config()
    endpoint = args.endpoint or cfg["mllm"]["endpoint"]
    mode = args.schema_mode or cfg["mllm"].get("schema_mode", "response_format")
    paths = project_paths()
    onto = load_ontology(paths["ontology"])
    schema = json.loads(build_ontology(paths["ontology"], paths["ontology_build"])["output_schema"]
                        .read_text(encoding="utf-8"))
    graphs = synthetic_graphs() if args.synthetic else load_graphs(args.work_glob or "results/work/*")
    if not graphs:
        raise SystemExit("no scene_graph.json found; run `verdict-run --preset packets` first or use --synthetic")
    run_name = args.run_name or "smoke_" + re.sub(r"[^0-9A-Za-z.-]+", "_", args.model.split("/")[-1])
    run = start_run("x3_mllm", {"model": args.model, "endpoint": endpoint, "variants": args.variants,
                                "synthetic": args.synthetic, "work_glob": args.work_glob, "schema_mode": mode},
                    run_name, results_root=args.results_root)

    rows = []
    for variant in args.variants:
        n = 0
        for name, g in graphs:
            for sid in sorted(g.of_kind("sign")):
                if n >= args.limit:
                    break
                p = build_packet(g, sid, onto, variant, max_events=cfg["packet"]["max_events"],
                                 detector_top_k=cfg["packet"]["detector_top_k"])
                t0 = time.time()
                try:
                    raw = chat(messages(p), endpoint, args.model, 0.0,
                               json_schema=schema if p.constrained_output else None, schema_mode=mode)[0]
                except (urllib.error.URLError, OSError) as e:
                    raise SystemExit(f"cannot reach {endpoint}: {e} (is `vllm serve` running?)")
                row = {"variant": variant, "clip": name, "sign_id": sid, "latency_s": round(time.time() - t0, 2),
                       "detector_top": (p.sign_group or {}).get("main", {}).get("codes"),
                       "supplements": [{k: s.get(k) for k in ("id", "code", "text", "value")}
                                       for s in (p.sign_group or {}).get("supplements", [])],
                       "crops": ((p.sign_group or {}).get("main", {}).get("crops") or [])[:1],
                       "raw": raw, **evaluate(p, raw, onto)}
                rows.append(row)
                n += 1
        print(f"{variant}: {n} packets")

    write_jsonl(run / "predictions.jsonl", rows)
    metrics = {"model": args.model, "packets": len(rows)}
    for variant in args.variants:
        vr = [r for r in rows if r["variant"] == variant]
        if not vr:
            continue
        rate = lambda k: round(sum(bool(r.get(k)) for r in vr) / len(vr), 3)  # noqa: E731
        metrics[variant] = {"n": len(vr), "json_ok": rate("json_ok"), "ir_ok": rate("ir_ok"), "valid": rate("valid"),
                            "sign_is_top1": rate("sign_is_top1"),
                            "latency_median_s": statistics.median(r["latency_s"] for r in vr)}
    (run / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    write_report(run / "report.md", args.model, rows, metrics)
    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    print(f"-> {run}")


def write_report(path: Path, model: str, rows: List[Dict], metrics: Dict) -> None:
    lines = [f"# MLLM smoke test: {model}", "", "```json", json.dumps(metrics, indent=1, ensure_ascii=False), "```", "",
             "| Variant | Clip | Crop | Detector top | Supplements (OCR) | IR sign | End | Condition | Issues | s |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        crop = f"![]({Path(r['crops'][0]).as_uri()})" if r.get("crops") else ""
        top = ", ".join(f"{c.get('code')} {c.get('p')}" for c in (r.get("detector_top") or [])[:2])
        sups = "; ".join(f"{s.get('code')}: {' '.join(s.get('text') or [])}" for s in r.get("supplements") or [])
        issues = r.get("error") or ", ".join(r.get("issues", [])) or "ok"
        cond = json.dumps(r.get("condition"), ensure_ascii=False) if r.get("condition") else ""
        lines.append(f"| {r['variant']} | {r['clip']} | {crop} | {top} | {sups} | {r.get('sign', '')} "
                     f"| {r.get('end_type', '')} {r.get('end_event', '')} | {cond} | {issues} | {r['latency_s']} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
