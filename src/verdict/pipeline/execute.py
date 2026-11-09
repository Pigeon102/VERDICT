"""Execute pipeline stages on one clip. One function per stage in verdict.pipeline.stages.

Every function reads its inputs from the clip work dir (ctx.work) and writes its
outputs there; the runner (verdict.pipeline.run) handles ordering and caching.
Heavy dependencies (ultralytics, cv2, vietocr, clingo, an MLLM server) are only
touched by the stages that need them.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from verdict.schemas.io import Event, OcrResult, SignGroup, Track
from verdict.schemas.packet import EvidencePacket, SceneObservationGraph
from verdict.utils.config import REPO_ROOT
from verdict.utils.jsonl import read_ego_csv, read_jsonl, write_ego_csv, write_jsonl


class StageError(RuntimeError):
    """A stage cannot run (missing dependency, input or implementation)."""


@dataclass
class Context:
    clip: Path                      # clip dir (or a video file / frame dir)
    work: Path                      # results/work/<clip_id>/
    cfg: Dict[str, Any]             # configs/pipeline.yaml (+ experiment override)
    paths: Dict[str, Path]          # verdict.utils.config.project_paths()
    prelabel_dir: Optional[Path] = None
    _cache: Dict[str, Any] = field(default_factory=dict)

    @property
    def clip_id(self) -> str:
        return self.clip.stem if self.clip.is_file() else self.clip.name

    @property
    def source(self) -> Path:
        if "source" not in self._cache:
            from verdict.perception.frames import resolve_source
            self._cache["source"] = resolve_source(self.clip)
        return self._cache["source"]

    @property
    def onto(self):
        if "onto" not in self._cache:
            from verdict.ontology.loader import load_ontology
            self._cache["onto"] = load_ontology(self.paths["ontology"])
        return self._cache["onto"]

    @property
    def onto_build(self) -> Dict[str, Path]:
        """Compile the ontology once per process into ontology/build/."""
        if "build" not in self._cache:
            from verdict.ontology.compiler import build
            self._cache["build"] = build(self.paths["ontology"], self.paths["ontology_build"])
        return self._cache["build"]

    def f(self, name: str) -> Path:
        return self.work / name

    def tracks(self, with_candidates: bool = True) -> List[Track]:
        out = read_jsonl(self.f("tracks.jsonl"), Track)
        if with_candidates and self.f("supp_candidates.jsonl").exists():
            out += read_jsonl(self.f("supp_candidates.jsonl"), Track)
        return out

    def meta(self) -> Dict[str, Any]:
        return json.loads(self.f("source.json").read_text(encoding="utf-8"))


def _need(ctx: Context, *names: str) -> None:
    missing = [n for n in names if not ctx.f(n).exists()]
    if missing:
        raise StageError(f"missing inputs {missing} in {ctx.work} (run the earlier stages first)")


def _supp_detector_classes(ctx: Context) -> set:
    return {cls for cls, code in ctx.onto.class_map().items() if code in ctx.onto.supplement_codes()}


# --- perception ------------------------------------------------------------------

def detect_track(ctx: Context) -> None:
    from verdict.perception import detect_track as dt
    from verdict.perception.frames import fps_of, num_frames

    c = ctx.cfg["detect_track"]
    weights = ctx.paths["root"] / c["weights"]
    if not weights.exists():
        raise StageError(f"weights not found: {weights} (gh release download checkpoints-v1 -R Pigeon102/VERDICT -D checkpoints)")
    stride = 1 if ctx.source.is_dir() else c.get("frame_stride", 1)   # frame folders are already sparse
    tracks = dt.run(ctx.source, weights, _supp_detector_classes(ctx), imgsz=c["imgsz"], conf=c["conf"],
                    tracker=c["tracker"], frame_stride=stride, device=c.get("device"),
                    relink_max_gap=c.get("relink_max_gap", 2), relink_max_dist=c.get("relink_max_dist", 0.25))
    write_jsonl(ctx.f("tracks.jsonl"), tracks)
    meta = {"clip_id": ctx.clip_id, "source": str(ctx.source), "num_frames": num_frames(ctx.source),
            "fps": c.get("fps") or fps_of(ctx.source, ctx.cfg["ego_s"].get("fps", 30))}
    ctx.f("source.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")


def supp_candidates(ctx: Context) -> None:
    from verdict.perception.frames import iter_frames
    from verdict.perception.supp_candidates import frames_needed, propose

    _need(ctx, "tracks.jsonl")
    c = ctx.cfg["supp_candidates"]
    tracks = ctx.tracks(with_candidates=False)
    cands: List[Track] = []
    if c.get("enabled", True) and tracks:
        cands = propose(tracks, iter_frames(ctx.source, wanted=frames_needed(tracks)),
                        min_score=c["min_score"], height_ratio=c["height_ratio"])
    write_jsonl(ctx.f("supp_candidates.jsonl"), cands)


def crop_select(ctx: Context) -> None:
    from verdict.perception.crop_select import collect_crops
    from verdict.perception.frames import iter_frames

    _need(ctx, "tracks.jsonl")
    tracks = ctx.tracks()
    wanted = {f for t in tracks for f in t.frames}
    crops = collect_crops(tracks, iter_frames(ctx.source, wanted=wanted) if wanted else [], ctx.f("crops"),
                          k=ctx.cfg["crop_select"]["top_k"])
    write_jsonl(ctx.f("crops.jsonl"), [{"track_id": t, "crops": p} for t, p in sorted(crops.items())])


def grouping(ctx: Context) -> None:
    from verdict.perception.grouping import group_signs

    _need(ctx, "tracks.jsonl")
    write_jsonl(ctx.f("sign_groups.jsonl"), group_signs(ctx.tracks(), **ctx.cfg["grouping"]))


def prelabel(ctx: Context) -> None:
    from verdict.perception.frames import iter_frames
    from verdict.perception.prelabel import export, load_classes, pick_frames

    _need(ctx, "tracks.jsonl")
    out = ctx.prelabel_dir or ctx.paths["results"] / "prelabel" / "default"
    tracks = ctx.tracks()
    wanted = pick_frames(tracks, ctx.cfg["prelabel"]["max_frames_per_clip"])
    classes = load_classes(out, [])
    n = export(ctx.clip_id, tracks, iter_frames(ctx.source, wanted=wanted) if wanted else [], out, classes)
    ctx.f("prelabel.json").write_text(json.dumps({"out": str(out), "boxes": n}), encoding="utf-8")


def ocr(ctx: Context) -> None:
    import cv2

    from verdict.perception.ocr import VietOcrRecognizer, read_supplement

    _need(ctx, "sign_groups.jsonl", "crops.jsonl")
    c = ctx.cfg["ocr"]
    cmap = ctx.onto.class_map()
    crops = {r["track_id"]: r["crops"] for r in read_jsonl(ctx.f("crops.jsonl"))}
    by_id = {t.track_id: t for t in ctx.tracks()}
    rec = VietOcrRecognizer(c["vietocr_config"], c.get("device", "cuda:0"))
    out = []
    for g in read_jsonl(ctx.f("sign_groups.jsonl"), SignGroup):
        for tid in g.supp_tracks:
            imgs = [cv2.imread(str(ctx.work / p)) for p in crops.get(tid, [])[: c["vote_over_top_k"]]]
            code = cmap.get(by_id[tid].top_class, "unknown")
            out.append(read_supplement(tid, code, [i for i in imgs if i is not None], rec))
    write_jsonl(ctx.f("ocr.jsonl"), out)


# --- geometry, events ------------------------------------------------------------

def ego_s(ctx: Context) -> None:
    from verdict.geometry.ego_s import estimate

    _need(ctx, "source.json")
    c, meta = ctx.cfg["ego_s"], ctx.meta()
    try:
        if c["method"] == "constant_speed":
            states = estimate(str(ctx.source), "constant_speed", num_frames=max(meta["num_frames"], 1),
                              fps=meta["fps"], speed_mps=c.get("speed_mps", 8.0))
        else:
            states = estimate(str(ctx.source), c["method"])
    except NotImplementedError as e:
        raise StageError(f"{e}. For a smoke test set ego_s.method: constant_speed") from e
    write_ego_csv(ctx.f("ego_s.csv"), states)


def events(ctx: Context) -> None:
    from verdict.events.collect import classify_junctions, from_tracks, merge, video_end
    from verdict.events.intersection import from_scores

    _need(ctx, "tracks.jsonl", "ego_s.csv")
    states = read_ego_csv(ctx.f("ego_s.csv"))
    family = {c: e["family"] for c, e in ctx.onto.entries.items() if e.get("family")}
    values = {}
    if ctx.f("speeds.json").exists():      # numbers read from the sign crops (scripts/read_speed_crops.py)
        values = {int(k): v["speed_kmh"] for k, v in json.loads(ctx.f("speeds.json").read_text(encoding="utf-8")).items()
                  if v.get("speed_kmh")}
    fps = (ctx.meta() or {}).get("fps") or 30.0
    groups = [from_tracks(ctx.tracks(with_candidates=False), ctx.onto.class_map(), states, family, values,
                          min_gap_frames=round(3 * fps))]
    scores = ctx.f("intersection_scores.json")     # written by the X5 model when available
    if scores.exists():
        sc = json.loads(scores.read_text(encoding="utf-8"))
        groups.append(classify_junctions(from_scores(sc["scores"], sc["frame_step"], states,
                                                     ctx.cfg["events"]["intersection_threshold"])))
    groups.append([video_end(states)])
    write_jsonl(ctx.f("events.jsonl"), merge(*groups))


# --- representation ---------------------------------------------------------------

def scene_graph(ctx: Context) -> None:
    from verdict.scene.graph import build

    _need(ctx, "tracks.jsonl", "sign_groups.jsonl", "events.jsonl", "ego_s.csv")
    crops = {}
    if ctx.f("crops.jsonl").exists():
        crops = {r["track_id"]: [str((ctx.work / p).resolve()) for p in r["crops"]]
                 for r in read_jsonl(ctx.f("crops.jsonl"))}
    tracks = ctx.tracks()
    for t in tracks:
        t.best_crops = crops.get(t.track_id, [])
    ocr_rows = read_jsonl(ctx.f("ocr.jsonl"), OcrResult) if ctx.f("ocr.jsonl").exists() else []
    cmap = {**ctx.onto.class_map(), "supplement_candidate": "supplement_candidate"}
    params = {c: ctx.onto.params_for_class(c) for c in ctx.onto.class_map() if ctx.onto.params_for_class(c)}
    g = build(tracks, read_jsonl(ctx.f("sign_groups.jsonl"), SignGroup), ocr_rows,
              read_jsonl(ctx.f("events.jsonl"), Event), read_ego_csv(ctx.f("ego_s.csv")), cmap, params)
    ctx.f("scene_graph.json").write_text(json.dumps({"nodes": g.nodes, "edges": g.edges}, ensure_ascii=False,
                                                    indent=1), encoding="utf-8")


def load_graph(path: Path) -> SceneObservationGraph:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return SceneObservationGraph(nodes=d["nodes"], edges=[tuple(e) for e in d["edges"]])


def _i0_frames(ctx: Context, n: int, max_width: int = 0, span: Optional[Tuple[int, int]] = None) -> List[str]:
    """n frames spread over the clip (or over span = (first, last) frame) for I0; video frames are downscaled to
    max_width (0 = keep), since 8 full 2560x1440 frames exceed a 16k-token context."""
    from verdict.perception.frames import frame_files, iter_frames, num_frames

    src = ctx.source
    if src.is_dir():
        files = frame_files(src)
        idx = sorted({int(i * len(files) / n) for i in range(n)}) if len(files) > n else range(len(files))
        return [str(files[i].resolve()) for i in idx]
    import cv2

    total = num_frames(src)
    a, b = (0, total - 1) if span is None else (max(0, span[0]), min(total - 1, span[1]))
    wanted = {a + int(i * (b - a + 1) / n) for i in range(n)}
    out_dir = ctx.f("i0_frames")
    out_dir.mkdir(exist_ok=True)
    paths = []
    for i, img in iter_frames(src, wanted=wanted):
        p = out_dir / f"{i:06d}.jpg"
        if max_width and img.shape[1] > max_width:
            img = cv2.resize(img, (max_width, round(img.shape[0] * max_width / img.shape[1])),
                             interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(p), img)
        paths.append(str(p.resolve()))
    return paths


def packet(ctx: Context) -> None:
    from verdict.packet.builder import build

    _need(ctx, "scene_graph.json")
    c = ctx.cfg["packet"]
    g = load_graph(ctx.f("scene_graph.json"))
    i0 = c["variant"] == "I0"
    frames = _i0_frames(ctx, c["i0_num_frames"], c.get("i0_max_width", 0)) if i0 else None
    signs = sorted(g.of_kind("sign"))
    if c.get("skip_unmapped", True):
        # a track whose top-k holds no regulation code of the ontology (traffic light, mandatory arrow...) gets no
        # packet: otherwise the MLLM invents a code for it and the non-blocking sign_not_in_candidates lets it through
        main = set(ctx.onto.main_codes())
        signs = [sid for sid in signs if any(code in main for code, _ in g.nodes[sid].get("codes", []))]
    spans = {}
    if i0 and c.get("i0_around_candidate", False):
        # frames-only still has to say which sign is asked about: sample around the candidate's track (S<track_id>)
        pad = c.get("i0_pad_frames", 15)
        spans = {f"S{t.track_id}": (min(t.frames) - pad, max(t.frames) + pad) for t in ctx.tracks(with_candidates=False)
                 if t.frames}
    packets = [build(g, sid, ctx.onto, c["variant"],
                     frames=_i0_frames(ctx, c["i0_num_frames"], c.get("i0_max_width", 0), spans[sid]) if sid in spans
                     else frames, max_events=c["max_events"], detector_top_k=c["detector_top_k"]) for sid in signs]
    write_jsonl(ctx.f(f"packets/{c['variant']}.jsonl"), packets)


def read_packets(path: Path) -> List[EvidencePacket]:
    return [EvidencePacket(**r) for r in read_jsonl(path)]


# --- reasoning --------------------------------------------------------------------

def mllm(ctx: Context) -> None:
    from verdict.mllm.client import chat
    from verdict.mllm.prompts import messages

    c, variant = ctx.cfg["mllm"], ctx.cfg["packet"]["variant"]
    _need(ctx, f"packets/{variant}.jsonl")
    if not c.get("model") or c["model"] == "TBD":
        raise StageError("set mllm.model (the name served by vLLM) in the experiment config or with --model")
    schema = json.loads(ctx.onto_build["output_schema"].read_text(encoding="utf-8"))
    glossary = ""
    if c.get("code_glossary", False):
        # the answer options of semantic.sign with their names: without them a model that only sees images can pick a
        # code from the enum but cannot know which code means which sign (it then takes the first ones, DP.133-135)
        glossary = " Các mã biển hợp lệ cho semantic.sign: " + "; ".join(
            f"{code} = {ctx.onto.entries[code]['name']}" for code in sorted(ctx.onto.main_codes())) + "."
    rows = []
    for p in read_packets(ctx.f(f"packets/{variant}.jsonl")):
        msgs = messages(p)
        if glossary:
            msgs[0] = {**msgs[0], "content": msgs[0]["content"] + glossary}
        # force_schema gives every variant the answer schema, so I0-I3 are compared with I4 on content, not on format
        js = schema if p.constrained_output or c.get("force_schema", False) else None
        raw = chat(msgs, c["endpoint"], c["model"], c["temperature"], json_schema=js,
                   schema_mode=c.get("schema_mode", "response_format"))[0]
        row = {"candidate_id": p.candidate_id, "raw": raw}
        if c.get("confidence_samples", 0) > 0 and c.get("sample_confidence", False):
            row["samples"] = chat(msgs, c["endpoint"], c["model"], c["confidence_temperature"], json_schema=js,
                                  n=c["confidence_samples"], schema_mode=c.get("schema_mode", "response_format"))
        rows.append(row)
    write_jsonl(ctx.f("ir_raw.jsonl"), rows)


def validate(ctx: Context) -> None:
    from verdict.mllm.confidence import field_agreement
    from verdict.mllm.parse import parse_ir
    from verdict.schemas.ir import IRFormatError
    from verdict.validator.validate import validate as check

    variant = ctx.cfg["packet"]["variant"]
    _need(ctx, "ir_raw.jsonl", f"packets/{variant}.jsonl")
    packets = {p.candidate_id: p for p in read_packets(ctx.f(f"packets/{variant}.jsonl"))}
    irs, report = [], []
    for row in read_jsonl(ctx.f("ir_raw.jsonl")):
        cid = row["candidate_id"]
        try:
            ir = parse_ir(row["raw"])
        except IRFormatError as e:
            report.append({"candidate_id": cid, "ok": False, "issues": ["ir_format"], "detail": str(e)})
            continue
        ir.regulation_id = cid
        if row.get("samples"):
            samples = []
            for s in row["samples"]:
                try:
                    samples.append(parse_ir(s))
                except IRFormatError:
                    pass
            ir.confidence = field_agreement(ir, samples)
        res = check(ir, packets[cid], ctx.onto)
        report.append({"candidate_id": cid, "ok": res.ok, "issues": res.codes(),
                       "detail": [i.message for i in res.issues]})
        if res.ok:
            irs.append(ir.to_dict())
    write_jsonl(ctx.f("ir.jsonl"), irs)
    write_jsonl(ctx.f("validation.jsonl"), report)


def reason(ctx: Context) -> None:
    """One row per regulation candidate of the clip, including the ones without a usable IR, so X6
    counts them as abstentions (not as missed signs):
        {clip_id, regulation, sign, start_s, zone, end_event, end_type, abstain, effective, confidence}
    All regulations of the clip are solved together with asp/priority.lp."""
    from verdict.reasoning.asp_runner import run
    from verdict.reasoning.facts import atom, to_facts
    from verdict.schemas.ir import RegulatoryIR

    variant = ctx.cfg["packet"]["variant"]
    _need(ctx, "ir.jsonl", f"packets/{variant}.jsonl")
    s_scale = ctx.cfg["reasoning"]["s_scale"]
    packets = {p.candidate_id: p for p in read_packets(ctx.f(f"packets/{variant}.jsonl"))}
    irs = {r["regulation_id"]: RegulatoryIR.from_dict(r) for r in read_jsonl(ctx.f("ir.jsonl"))}
    rejected = {}
    if ctx.f("validation.jsonl").exists():
        rejected = {r["candidate_id"]: r for r in read_jsonl(ctx.f("validation.jsonl")) if not r["ok"]}
    facts: List[str] = []
    for cid, ir in irs.items():
        facts += to_facts(ir, packets[cid], s_scale)
    try:
        consts = {"conf_min": round(ctx.cfg["reasoning"]["event_conf_min"] * 100)}
        res = run(facts, REPO_ROOT / "asp" / "zone.lp", ctx.onto_build["facts"], s_scale, consts,
                  extra=[REPO_ROOT / "asp" / "priority.lp"]) if irs else {}
    except ImportError as e:
        raise StageError("clingo not installed (pip install clingo)") from e
    rows = []
    for cid, p in sorted(packets.items()):
        ir = irs.get(cid)
        start = p.s_sign
        codes = (p.sign_group or {}).get("main", {}).get("codes") or []
        row = {"clip_id": ctx.clip_id, "regulation": cid, "sign": None, "detector_sign": codes[0]["code"] if codes else None,
               "start_s": start, "zone": None, "end_event": None, "end_type": None, "abstain": [],
               "effective": False, "confidence": None}
        if ir is None:
            v = rejected.get(cid)
            row["abstain"] = [f"validator:{c}" for c in v["issues"]] if v else ["no_ir"]
            rows.append(row)
            continue
        if start is not None:
            start += float(ir.start.get("offset_m", 0) or 0)
        r = res.get(atom(cid))
        types = {atom(e["id"]): (e["id"], e["type"]) for e in p.timeline}
        end_id, end_type = types.get(r.end_event, (None, None)) if r and r.end_event else (None, None)
        if r and r.zone and r.zone[1] is None:
            end_type = "open"
        elif r and r.zone and end_id is None:
            end_type = "length" if ir.end_event == "length" else end_type
        row.update(sign=ir.sign, start_s=start, zone=list(r.zone) if r and r.zone else None, end_event=end_id,
                   end_type=end_type, abstain=list(r.abstain) if r else ["no_model"],
                   effective=bool(r and r.zone and not r.suppressed), confidence=ir.confidence)
        if r and r.overridden_on:
            row["overridden_on"] = [{"aspect": a, "by": b} for a, b in r.overridden_on]
        rows.append(row)
    write_jsonl(ctx.f("zones.jsonl"), rows)


EXECUTORS: Dict[str, Callable[[Context], None]] = {
    "detect_track": detect_track, "supp_candidates": supp_candidates, "crop_select": crop_select,
    "grouping": grouping, "prelabel": prelabel, "ocr": ocr, "ego_s": ego_s, "events": events,
    "scene_graph": scene_graph, "packet": packet, "mllm": mllm, "validate": validate, "reason": reason,
}


def dump_tracks_summary(ctx: Context) -> Dict[str, Any]:
    """Small per-clip summary printed by the runner."""
    out: Dict[str, Any] = {}
    for name in ("tracks.jsonl", "supp_candidates.jsonl", "sign_groups.jsonl", "events.jsonl", "ir.jsonl", "zones.jsonl"):
        if ctx.f(name).exists():
            out[name] = sum(1 for _ in ctx.f(name).open(encoding="utf-8"))
    return out

