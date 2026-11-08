"""Import zone annotations into the pipeline's formats.

    python scripts/import_annotations.py exports/*.json --name d8_batch01
    python scripts/import_annotations.py exports/*.json --name d8_batch01 --x6-gold    # + s from ego_s.csv

Two input formats are read (detected per file):
    verdict-annotations/2  tools/annotator/verdict_annotator.html (built from the ontology): QCVN code,
                           frames, end_reason, supplement texts and D6 events are already in the file;
                           also writes events.jsonl (D6)
    verdict_dataset.json   the older Verdict Zone Annotator (below); needs configs/annotation_type_map.yaml

The annotator (https://claude.ai/artifact/7YygN2vfL7Pwb4UVQ1QjKW) exports one JSON with
`facts: [...]`, one fact per regulation seen in a clip. Use that JSON, not the annotator's
facts.lp: most of its predicates are not valid ASP (floats, mm:ss times, {..} sets, fps=30).

Writes data/05_silver_zone/annotations/<name>/:
    zones.jsonl   one normalised record per fact (QCVN code, clip id, frames, scopes, ...)
    facts.lp      clingo-valid facts: gold_regulation/2, gold_zone_frames/3, gold_zone_open/2,
                  gold_start_before_clip/1, gold_lane/2, gold_vehicle/2, gold_end_reason/2
    report.md     every record with its issues; fix them in the annotator and re-export
    gold.jsonl    (--x6-gold) {regulation, clip_id, sign, zone: [s0, s1|null], clip_end, end_reason},
                  s read from results/work/<clip>/ego_s.csv at the labelled frames, so gold and
                  prediction use the same s estimator (docs/03_du_lieu.md)

Frames are the source of truth for the zone (temporal.frame_start / frame_end); the annotator's
s in metres is kept only as a hint. Exit code 1 if any record has an error-level issue.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verdict.geometry.ego_s import s_at  # noqa: E402
from verdict.perception.ocr_grammar import parse as parse_plate  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.utils.config import load_yaml, project_paths  # noqa: E402
from verdict.utils.jsonl import read_ego_csv, write_jsonl  # noqa: E402

CODE_RE = re.compile(r"\b(?:DP|P|R|W|I|S)\.\d+[a-z]?\b")
ERROR, WARN = "error", "warning"


def parse_mmss(t: Optional[str]) -> Optional[float]:
    if not t:
        return None
    m = re.fullmatch(r"\s*(?:(\d+):)?(\d+(?:\.\d+)?)\s*", str(t))
    if not m:
        return None
    return int(m.group(1) or 0) * 60 + float(m.group(2))


def clip_index(clips_root: Path) -> Dict[str, str]:
    """Video file stem / file name / clip id -> clip id (data/01_videos/<clip_id>)."""
    idx: Dict[str, str] = {}
    for d in sorted(p for p in clips_root.iterdir() if p.is_dir()) if clips_root.is_dir() else []:
        idx[d.name] = d.name
        meta = d / "meta.json"
        if meta.exists():
            m = json.loads(meta.read_text(encoding="utf-8"))
            vp = m.get("video_path") or ""
            if vp:
                idx.setdefault(Path(vp).name, d.name)
                idx.setdefault(Path(vp).stem, d.name)
    return idx


def resolve_clip(z: Dict[str, Any], idx: Dict[str, str]) -> Optional[str]:
    for key in (z.get("video_id"), z.get("source_clip")):
        if not key:
            continue
        key = str(key).strip()
        for k in (key, Path(key).name, Path(key).stem):
            if k in idx:
                return idx[k]
    return None


def normalise(fact: Dict[str, Any], src: str, type_map: Dict[str, Optional[str]], main_codes: List[str],
              ends_at: Dict[str, List[str]], idx: Dict[str, str]) -> Tuple[Dict[str, Any], List[Tuple[str, str, str]]]:
    issues: List[Tuple[str, str, str]] = []
    reg, z, t = fact.get("regulation", {}), fact.get("zone", {}), fact.get("temporal", {})
    rtype, value = reg.get("type"), (reg.get("value") or "").strip()

    typed = CODE_RE.search(value)
    code = typed.group(0) if typed else type_map.get(rtype)
    if code is None:
        issues.append((ERROR, "unmapped_type", f"type {rtype!r} has no QCVN code (configs/annotation_type_map.yaml) "
                                                f"and Value has no code"))
    elif code not in main_codes:
        issues.append((ERROR, "code_not_in_ontology", f"{code} is not a main sign in ontology/entries/"))

    clip = resolve_clip(z, idx)
    if clip is None:
        issues.append((ERROR, "clip_not_found", f"video_id={z.get('video_id')!r} source_clip={z.get('source_clip')!r} "
                                                 f"matches no folder in data/01_videos"))

    fps = float(t.get("fps") or 30)
    f0, f1 = t.get("frame_start"), t.get("frame_end")
    if f0 is None and not t.get("start_open"):
        s0 = parse_mmss(t.get("t_start"))
        f0 = None if s0 is None else round(s0 * fps)
    if f1 is None and not t.get("end_open"):
        s1 = parse_mmss(t.get("t_end"))
        f1 = None if s1 is None else round(s1 * fps)
    start_open, end_open = bool(t.get("start_open")), bool(t.get("end_open") or z.get("end_open"))
    if start_open and f0 is None:
        f0 = 0
    if f0 is None:
        issues.append((ERROR, "no_start", "mark t_start, or tick 'already active at clip start'"))
    if f1 is None and not end_open:
        issues.append((ERROR, "no_end", "mark t_end, or tick 'still active at clip end'"))
    if f0 is not None and f1 is not None and f1 < f0:
        issues.append((ERROR, "frame_order", f"frame_end {f1} < frame_start {f0}"))

    end_reason = fact.get("end_reason") or z.get("end_reason")
    if end_reason is None and not end_open:
        issues.append((WARN, "missing_end_reason", "D9 gold needs the end reason (intersection, DP.135, ...); "
                                                    "the annotator has no field for it yet"))
    elif end_reason and code in ends_at and end_reason not in ends_at[code] + ["video_end"]:
        issues.append((ERROR, "end_reason_not_allowed", f"{code} does not end at {end_reason!r} per the ontology"))
    if z.get("unit") == "meter" and (z.get("s_start") is not None or z.get("s_end") is not None):
        issues.append((WARN, "meters_are_hint", "s in metres is kept as a hint; the zone is taken from frames"))

    rec = {
        "regulation_id": f"{Path(src).stem}:{fact.get('id')}", "source_file": Path(src).name,
        "clip_id": clip, "sign": code, "reg_type": rtype, "value": value,
        "supplementary_info": reg.get("supplementary_info") or None,
        "frame_start": f0, "frame_end": None if end_open else f1, "fps": fps,
        "start_before_clip": start_open, "end_open": end_open, "end_reason": end_reason,
        "t_start": t.get("t_start"), "t_end": t.get("t_end"),
        "s_hint_m": [z.get("s_start"), z.get("s_end")] if z.get("unit") == "meter" else None,
        "lane_scope": fact.get("lane_scope") or ["ALL"], "vehicle_scope": fact.get("vehicle_scope") or ["all"],
        "condition": fact.get("condition"), "schedule": fact.get("schedule_note"), "lane_note": fact.get("lane_note"),
        "sign_bbox": z.get("sign_bbox"), "capture_time": z.get("capture_time"),
        "canvas_wh": [z.get("canvas_w"), z.get("canvas_h")], "lane_boundaries": z.get("lane_boundaries") or [],
        "linked_qa": fact.get("linked_qa") or [],
        "issues": [f"{lvl}:{c}" for lvl, c, _ in issues],
    }
    return rec, issues


V2 = "verdict-annotations/2"


def normalise_v2(reg: Dict[str, Any], doc: Dict[str, Any], src: str, onto, idx: Dict[str, str],
                 events: List[Dict[str, Any]], tol_frames: int) -> Tuple[Dict[str, Any], List[Tuple[str, str, str]]]:
    """One regulation of a verdict-annotations/2 file -> the same record shape as normalise()."""
    issues: List[Tuple[str, str, str]] = []
    video = doc.get("video") or {}
    code = reg.get("sign")
    if code not in onto.main_codes():
        issues.append((ERROR, "code_not_in_ontology", f"{code!r} is not a main sign in ontology/entries/"))
    elif onto.extent_kind(code) == "marker":
        issues.append((ERROR, "sign_is_marker", f"{code} is an end sign / marker, not a regulation"))
    clip = resolve_clip({"video_id": video.get("file"), "source_clip": Path(src).stem}, idx)
    if clip is None:
        issues.append((ERROR, "clip_not_found", f"video file {video.get('file')!r} matches no clip folder"))
    f0, f1 = reg.get("frame_start"), reg.get("frame_end")
    start_open, end_open = bool(reg.get("start_before_clip")), bool(reg.get("end_open"))
    if start_open:
        f0 = 0
    reason = None if end_open else reg.get("end_reason")
    if f0 is None:
        issues.append((ERROR, "no_start", "no start frame"))
    if not end_open:
        if f1 is None:
            issues.append((ERROR, "no_end", "no end frame and not end_open"))
        if reason is None:
            issues.append((ERROR, "missing_end_reason", "end_reason is required unless end_open"))
    if f0 is not None and f1 is not None and f1 < f0:
        issues.append((ERROR, "frame_order", f"frame_end {f1} < frame_start {f0}"))
    supps = []
    for x in reg.get("supplements") or []:
        parsed = parse_plate(x.get("code"), [x.get("text") or ""])
        supps.append({"code": x.get("code"), "text": x.get("text"), "value": parsed})
        if code in onto.main_codes() and x.get("code") not in onto.supplements_allowed(code):
            issues.append((ERROR, "supplement_not_allowed", f"{x.get('code')} cannot modify {code}"))
    length = next((x["value"].get("distance_m") for x in supps if x["code"] == "S.501"), None)
    if code in onto.main_codes() and reason is not None:
        allowed = onto.ends_at(code) + (["length"] if "S.501" in onto.supplements_allowed(code) else [])
        if onto.extent_kind(code) == "road_entry":
            issues.append((ERROR, "road_entry_with_end", f"{code} has no end (Điều 26.3); use end_open"))
        elif reason not in allowed:
            issues.append((ERROR, "end_reason_not_allowed", f"{code} does not end at {reason!r} per the ontology"))
        if reason == "length" and length is None:
            issues.append((ERROR, "length_unreadable", "end_reason 'length' but no readable S.501 distance"))
    # the end event the annotator named should also be marked as a D6 event near the end frame
    if events and reason not in (None, "length") and f1 is not None:
        near = [e for e in events if e.get("type") == reason and e.get("frame") is not None
                and abs(int(e["frame"]) - int(f1)) <= tol_frames]
        if not near:
            issues.append((WARN, "end_event_not_marked",
                           f"no {reason!r} event within {tol_frames} frames of frame_end {f1} in the events tab"))
    rec = {
        "regulation_id": f"{Path(src).stem}:{reg.get('id')}", "source_file": Path(src).name, "format": V2,
        "clip_id": clip, "sign": code, "reg_type": None, "value": None, "supplementary_info": None,
        "supplements": supps, "extent_length_m": length if reason == "length" else None,
        "frame_start": f0, "frame_end": None if end_open else f1, "fps": float(video.get("fps") or 30),
        "sign_frame": reg.get("sign_frame"), "start_before_clip": start_open, "end_open": end_open,
        "end_reason": reason, "t_start": None, "t_end": None, "s_hint_m": None,
        "lane_scope": reg.get("lane_scope") or ["ALL"], "vehicle_scope": reg.get("vehicle_scope") or ["all"],
        "condition": None, "schedule": next((x["text"] for x in supps if x["code"] == "S.508"), None),
        "lane_note": None, "note": reg.get("note") or None, "annotator": doc.get("annotator") or None,
        "sign_bbox": None, "capture_time": None, "canvas_wh": [None, None], "lane_boundaries": [], "linked_qa": [],
        "issues": [f"{lvl}:{c}" for lvl, c, _ in issues],
    }
    return rec, issues


def atom(s: str) -> str:
    a = re.sub(r"[^0-9a-zA-Z_]", "_", s).lower()
    return a if a[:1].isalpha() else "r_" + a


def q(s: str) -> str:
    return '"' + str(s).replace('"', "'") + '"'


def to_facts(rec: Dict[str, Any]) -> List[str]:
    r = atom(rec["regulation_id"])
    out = [f"% {rec['regulation_id']} clip={rec['clip_id']}"]
    if rec["sign"]:
        out.append(f"gold_regulation({r},{q(rec['sign'])}).")
    if rec["clip_id"]:
        out.append(f"gold_clip({r},{q(rec['clip_id'])}).")
    if rec["frame_start"] is not None:
        if rec["end_open"]:
            out.append(f"gold_zone_open({r},{int(rec['frame_start'])}).")
        elif rec["frame_end"] is not None:
            out.append(f"gold_zone_frames({r},{int(rec['frame_start'])},{int(rec['frame_end'])}).")
    if rec["start_before_clip"]:
        out.append(f"gold_start_before_clip({r}).")
    out += [f"gold_lane({r},{q(x)})." for x in rec["lane_scope"]]
    out += [f"gold_vehicle({r},{q(x)})." for x in rec["vehicle_scope"]]
    if rec["end_reason"]:
        out.append(f"gold_end_reason({r},{q(rec['end_reason'])}).")
    for x in rec.get("supplements") or []:
        out.append(f"gold_supplement({r},{q(x['code'])}).")
    if rec.get("extent_length_m") is not None:
        out.append(f"gold_extent_len_m({r},{round(float(rec['extent_length_m']))}).")
    return out


def x6_gold(recs: List[Dict[str, Any]], work_root: Path) -> Tuple[List[Dict[str, Any]], List[str]]:
    rows, skipped = [], []
    for rec in recs:
        if rec["issues"] and any(i.startswith(ERROR) for i in rec["issues"]):
            skipped.append(f"{rec['regulation_id']}: has errors")
            continue
        ego = work_root / rec["clip_id"] / "ego_s.csv"
        if not ego.exists():
            skipped.append(f"{rec['regulation_id']}: no {ego} (run verdict-run --until ego_s on the clip)")
            continue
        st = read_ego_csv(ego)
        s0 = s_at(st, rec["frame_start"]).s
        s1 = None if rec["end_open"] else s_at(st, rec["frame_end"]).s
        rows.append({"regulation": rec["regulation_id"], "clip_id": rec["clip_id"], "sign": rec["sign"],
                     "frame_start": rec["frame_start"], "frame_end": rec["frame_end"],
                     "zone": [round(s0, 2), None if s1 is None else round(s1, 2)],
                     "clip_end": round(st[-1].s, 2), "end_reason": rec["end_reason"]})
    return rows, skipped


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("exports", nargs="+", help="annotation exports (verdict-annotations/2 or verdict_dataset.json)")
    ap.add_argument("--name", required=True, help="batch name -> data/05_silver_zone/annotations/<name>/")
    ap.add_argument("--type-map", default=str(ROOT / "configs" / "annotation_type_map.yaml"))
    ap.add_argument("--out-root", default=None, help="default: data/05_silver_zone/annotations")
    ap.add_argument("--work-root", default=None, help="default: results/work (for --x6-gold)")
    ap.add_argument("--clips-root", default=None,
                    help="folder of <clip_id>/video.mp4 dirs (default: data/01_videos); v2 files also match "
                         "a clip dir named like the export file, e.g. data/subset_for_test/videos")
    ap.add_argument("--x6-gold", action="store_true", help="also write gold.jsonl with s from ego_s.csv")
    ap.add_argument("--end-event-tol-s", type=float, default=0.5,
                    help="v2 files: the end_reason event must be marked within this many seconds of frame_end")
    args = ap.parse_args()

    paths = project_paths()
    onto = load_ontology(paths["ontology"])
    main_codes = onto.main_codes()
    ends_at = {c: onto.ends_at(c) for c in main_codes}
    type_map = load_yaml(args.type_map)
    idx = clip_index(Path(args.clips_root) if args.clips_root else paths["data"] / "01_videos")
    out = Path(args.out_root or paths["data"] / "05_silver_zone" / "annotations") / args.name
    out.mkdir(parents=True, exist_ok=True)

    recs, report, events = [], [], []
    for f in args.exports:
        data = json.loads(Path(f).read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("format") == V2:
            video = data.get("video") or {}
            fps = float(video.get("fps") or 30)
            evs = data.get("events") or []
            clip = resolve_clip({"video_id": video.get("file"), "source_clip": Path(f).stem}, idx)
            events += [{"clip_id": clip, "event_id": f"{Path(f).stem}:{e.get('id')}", "type": e.get("type"),
                        "frame": e.get("frame"), "note": e.get("note") or None} for e in evs]
            for reg in data.get("regulations") or []:
                rec, issues = normalise_v2(reg, data, f, onto, idx, evs, round(args.end_event_tol_s * fps))
                recs.append(rec)
                report.append((rec, issues))
            continue
        facts = data.get("facts", data if isinstance(data, list) else [])
        for fact in facts:
            rec, issues = normalise(fact, f, type_map, main_codes, ends_at, idx)
            recs.append(rec)
            report.append((rec, issues))

    write_jsonl(out / "zones.jsonl", recs)
    write_jsonl(out / "events.jsonl", events)
    lines = ["% Generated by scripts/import_annotations.py from " + ", ".join(Path(f).name for f in args.exports)]
    for rec in recs:
        lines += to_facts(rec)
    for e in events:
        if e["type"] and e["frame"] is not None:
            lines.append(f"gold_event({atom(e['event_id'])},{q(e['clip_id'] or '?')},{q(e['type'])},{int(e['frame'])}).")
    (out / "facts.lp").write_text("\n".join(lines) + "\n", encoding="utf-8")

    n_err = sum(any(l == ERROR for l, _, _ in iss) for _, iss in report)
    md = [f"# Import `{args.name}`", "", f"{len(recs)} regulations, {len(events)} events; {n_err} regulations with errors, "
          f"{sum(bool(iss) and not any(l == ERROR for l, _, _ in iss) for _, iss in report)} with warnings only.", "",
          "| Record | Clip | Sign | Frames | Issues |", "| --- | --- | --- | --- | --- |"]
    for rec, iss in report:
        fr = f"{rec['frame_start']}–{'open' if rec['end_open'] else rec['frame_end']}"
        txt = "<br>".join(f"**{l}** `{c}`: {m}" for l, c, m in iss) or "ok"
        md.append(f"| {rec['regulation_id']} | {rec['clip_id'] or '?'} | {rec['sign'] or '?'} | {fr} | {txt} |")
    if args.x6_gold:
        rows, skipped = x6_gold(recs, Path(args.work_root) if args.work_root else paths["results"] / "work")
        write_jsonl(out / "gold.jsonl", rows)
        md += ["", f"## gold.jsonl: {len(rows)} rows"] + [f"- skipped {s}" for s in skipped]
    (out / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{len(recs)} regulations, {len(events)} events ({n_err} regulations with errors) -> {out}")
    sys.exit(1 if n_err else 0)


if __name__ == "__main__":
    main()
