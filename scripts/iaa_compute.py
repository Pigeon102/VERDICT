"""Inter-annotator agreement between the gold labels and a second annotator (paper: Annotation).

    python scripts/iaa_compute.py --second labels/streetview_v3/iaa/second_annotator_nhut.csv [--out labels/streetview_v3/iaa/iaa_results.md]

Compares, on the 30 sampled regulations:
  code          : second code equals the gold sign code.
  applies       : yes / no agreement and Cohen's kappa (items where either side says unsure are left out and counted).
  pass frame    : only where both say the sign applies and both give a frame; share within 1 s (25 frames) and median absolute difference.
  end           : only for P.130 / P.131a / P.127 where the gold applies; the end KIND agrees (intersection), and the end time is within 3 s.
Time of an end is computed on a continuous axis, clip number * 4500 frames + frame, at 25 frames per second (an error of at most 16 frames per clip
boundary, far below the 3 s tolerance). Intervals are 95 % Wilson intervals.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FPS, CLIP_FRAMES = 25.0, 4500
ZONE_CODES = {"P.130", "P.131a", "P.127"}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def kappa(pairs: list[tuple[str, str]]) -> float:
    n = len(pairs)
    if n == 0:
        return float("nan")
    po = sum(a == b for a, b in pairs) / n
    labels = {x for p in pairs for x in p}
    pe = sum((sum(a == l for a, _ in pairs) / n) * (sum(b == l for _, b in pairs) / n) for l in labels)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def t_of(clip: str, frame: int) -> float:
    m = re.search(r"(\d+)$", clip)
    return (int(m.group(1)) * CLIP_FRAMES + frame) / FPS


def fmt(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * k / n:.0f}% (95% CI {100 * lo:.0f} to {100 * hi:.0f}%)" if n else "n/a"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--second", type=Path, required=True)
    ap.add_argument("--sample", type=Path, default=ROOT / "labels/streetview_v3/iaa/sample.json")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    sample = [i["item"] for i in json.loads(a.sample.read_text(encoding="utf-8"))["items"]]
    second = {r["item"]: r for r in csv.DictReader(a.second.open(encoding="utf-8-sig"))}
    gold = {}
    for f in (ROOT / "labels/streetview_v3/annotations").glob("*.json"):
        for r in json.loads(f.read_text(encoding="utf-8"))["regulations"]:
            gold[f"{f.stem}|{r['id']}"] = r
    done = [k for k in sample if second.get(k, {}).get("status") == "ok"]
    code_k = code_n = app_n = app_unsure = pass_n = pass_k = end_n = end_kind_k = end_t_k = 0
    app_pairs: list[tuple[str, str]] = []
    pass_d: list[float] = []
    for k in done:
        g, s = gold[k], second[k]
        code_n += 1
        code_k += s["code"] == g["sign"]
        ga = g.get("applies_to_ego_road")
        ga = ga.get("value") if isinstance(ga, dict) else ga
        sa = s["applies"]
        if ga in ("yes", "no") and sa in ("yes", "no"):
            app_pairs.append((ga, sa))
        else:
            app_unsure += 1
        if ga == "yes" and sa == "yes" and s["pass_frame"]:
            d = abs(int(s["pass_frame"]) - int(g["frame_start"]))
            pass_n += 1
            pass_k += d <= FPS
            pass_d.append(d / FPS)
        e = g.get("end")
        if g["sign"] in ZONE_CODES and ga == "yes" and isinstance(e, dict) and sa == "yes":
            end_n += 1
            end_kind_k += s["end_kind"] == "intersection"
            if s["end_clip"] and s["end_frame"]:
                end_t_k += abs(t_of(s["end_clip"], int(s["end_frame"])) - t_of(e["clip"], int(e["frame"]))) <= 3.0
    app_k = sum(x == y for x, y in app_pairs)
    lines = [
        f"# Inter-annotator agreement (second annotator: {a.second.stem.replace('second_annotator_', '')})",
        "",
        f"Sample: {len(sample)} regulations, {len(done)} labelled by the second annotator (status ok). The gold side is the final label in `annotations/`.",
        "",
        "| Field | Agreement |",
        "| --- | --- |",
        f"| Sign code | {fmt(code_k, code_n)} |",
        f"| Applies to the ego road (yes / no) | {fmt(app_k, len(app_pairs))}; Cohen's kappa {kappa(app_pairs):.2f}; {app_unsure} items left out (unsure on either side) |",
        f"| Pass frame within 1 s | {fmt(pass_k, pass_n)}; median absolute difference {statistics.median(pass_d):.2f} s |" if pass_d else "| Pass frame within 1 s | n/a |",
        f"| End kind (intersection) | {fmt(end_kind_k, end_n)} |",
        f"| End time within 3 s | {fmt(end_t_k, end_n)} |",
        "",
    ]
    # Breakdown (added 30/11 after the pass, to explain the disagreements; the second annotator's file is not changed)
    def app(k):
        ga = gold[k].get("applies_to_ego_road")
        return (ga.get("value") if isinstance(ga, dict) else ga), second[k]["applies"]
    zone = [k for k in done if gold[k]["sign"] in ZONE_CODES and all(v in ("yes", "no") for v in app(k))]
    nozone = [k for k in done if gold[k]["sign"] not in ZONE_CODES and all(v in ("yes", "no") for v in app(k))]
    fam = {"P.130": "stop", "P.131a": "stop"}
    code_fam = sum(fam.get(second[k]["code"], second[k]["code"]) == fam.get(gold[k]["sign"], gold[k]["sign"]) for k in done)
    end_both = [k for k in done if gold[k]["sign"] in ZONE_CODES and app(k) == ("yes", "yes")
                and isinstance(gold[k].get("end"), dict) and second[k]["end_clip"] and second[k]["end_frame"]]
    open_vs_end = sum(1 for k in done if gold[k]["sign"] in ZONE_CODES and app(k) == ("yes", "yes")
                      and second[k]["end_kind"] == "open" and isinstance(gold[k].get("end"), dict))
    blank_code = sum(1 for k in done if not second[k]["code"])
    lines += [
        "## Breakdown",
        "",
        "| Field | Agreement |",
        "| --- | --- |",
        f"| Applies, signs that create a zone (P.130, P.131a, P.127) | {fmt(sum(x == y for x, y in map(app, zone)), len(zone))} |",
        f"| Applies, signs without a zone (P.102 and other entry bans) | {fmt(sum(x == y for x, y in map(app, nozone)), len(nozone))} |",
        f"| Sign code, P.130 and P.131a counted as one family | {fmt(code_fam, code_n)}; {blank_code} items without a code from the second annotator |",
        f"| End time within 3 s, where both gave an end time | {fmt(end_t_k, len(end_both))} |",
        f"| Second annotator chose \"still open\" where the gold has an end | {open_vs_end} |",
        "",
    ]
    text = "\n".join(lines)
    print(text)
    out = a.out or a.second.with_name("iaa_results.md")
    out.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
