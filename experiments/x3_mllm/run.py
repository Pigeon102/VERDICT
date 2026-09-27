"""X3: run one packet variant on D8 episodes through the MLLM, validator and ASP.

Each episode dir holds scene_graph.json ({"nodes": ..., "edges": ...}) and
gold.json ({"sign", "end_type", "end_event", "condition"}) per sign node.
Outputs per run: predictions.jsonl and metrics.json.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verdict.eval.metrics import rule_prf
from verdict.mllm.client import chat
from verdict.mllm.parse import parse_ir
from verdict.mllm.prompts import messages
from verdict.ontology.loader import load_ontology
from verdict.packet.builder import build
from verdict.schemas.ir import IRFormatError
from verdict.schemas.packet import SceneObservationGraph
from verdict.utils.config import REPO_ROOT, load_yaml, pipeline_config
from verdict.utils.jsonl import write_jsonl
from verdict.utils.rundir import start_run
from verdict.validator.validate import validate


def load_graph(path: Path) -> SceneObservationGraph:
    d = json.loads(path.read_text(encoding="utf-8"))
    return SceneObservationGraph(nodes=d["nodes"], edges=[tuple(e) for e in d["edges"]])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(REPO_ROOT / "configs/experiments/x3_mllm.yaml"))
    ap.add_argument("--variant", default="I4")
    ap.add_argument("--model", required=True)
    ap.add_argument("--run-name", default=None)
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    cfg = load_yaml(args.config)
    pcfg = pipeline_config(args.config)
    onto = load_ontology(REPO_ROOT / "ontology")
    schema = json.loads((REPO_ROOT / "ontology/build/output_schema.json").read_text(encoding="utf-8"))
    run = start_run("x3_mllm", {**cfg, "variant": args.variant, "model": args.model}, args.run_name)

    preds, golds, rows = [], [], []
    episodes = sorted(p for p in (REPO_ROOT / cfg["dev_set"]).iterdir() if p.is_dir())[: args.limit]
    for ep in episodes:
        g = load_graph(ep / "scene_graph.json")
        gold = json.loads((ep / "gold.json").read_text(encoding="utf-8"))
        for sid in g.of_kind("sign"):
            p = build(g, sid, onto, args.variant, max_events=pcfg["packet"]["max_events"],
                      detector_top_k=pcfg["packet"]["detector_top_k"])
            out = chat(messages(p), pcfg["mllm"]["endpoint"], args.model, cfg["decoding"]["temperature"],
                       json_schema=schema if p.constrained_output else None)[0]
            row = {"episode": ep.name, "sign_id": sid, "raw": out}
            try:
                ir = parse_ir(out)
                v = validate(ir, p, onto)
                end_type = next((e["type"] for e in p.timeline if e["id"] == ir.end_event), ir.end_event)
                row.update(ir=ir.to_dict(), issues=v.codes(), ok=v.ok)
                preds.append({"sign": ir.sign, "end_type": end_type, "condition": ir.condition})
            except IRFormatError as e:
                row.update(error=str(e), ok=False)
            rows.append(row)
            if sid in gold:
                golds.append(gold[sid])
    write_jsonl(run / "predictions.jsonl", rows)
    metrics = {**rule_prf(preds, golds), "n_packets": len(rows),
               "invalid_rate": sum(not r["ok"] for r in rows) / max(len(rows), 1)}
    (run / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(metrics)


if __name__ == "__main__":
    main()
