"""Figures for the paper, from stored runs only (same scoring as make_tables).

    python experiments/verdict/make_figures.py      # -> experiments/verdict/figures/*.png (+ figures.json with the numbers)

fig_models.png       Zone IoU per model: VLM alone (with ontology) vs + perception (T9), dumbbell, one axis
fig_coverage_risk.png risk (share of decided zones with IoU < 0.5) vs coverage, zones sorted by confidence
fig_end_decision.png  where the zone end falls (correct ±3 s / early / late or open) for the four end-decision rules (T10)

    python experiments/verdict/make_figures.py --lang en   # English labels, PDF + PNG -> figures/en/ (paper)
Palette: dataviz reference categorical slots 1-4 (validated colour-blind safe), text in neutral ink, thin marks.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import make_tables as T  # noqa: E402
import score as SC  # noqa: E402
from verdict.eval import verdict_metrics as vm  # noqa: E402
from verdict.eval.metrics import zone_iou  # noqa: E402

OUT = os.path.join(ROOT, "experiments/verdict/figures")
LANG = "en" if "--lang" in sys.argv and sys.argv[sys.argv.index("--lang") + 1] == "en" else "vi"
if LANG == "en":
    OUT = os.path.join(OUT, "en")
TXT = {"vi": {"iou": "Zone IoU đầu–cuối (test)", "alone": "VLM đơn (có ontology)", "rules": "Perception + luật",
              "cov": "Độ phủ (tỉ lệ vùng vàng có vùng dự đoán)", "risk": "Rủi ro (IoU < 0,5)",
              "llm": "VLM tự quyết\n(không ASP)", "const": "Độ dài\nhằng số", "hard": "Luật cứng\n(không ASP)",
              "decided": "Tỉ lệ vùng đã quyết (test)", "ok": "đúng ±3 s", "early": "kết thúc sớm", "late": "muộn / mở"},
       "en": {"iou": "End-to-end Zone IoU (test)", "alone": "VLM alone (with ontology)", "rules": "Perception + rules",
              "cov": "Coverage (share of gold zones with a predicted zone)", "risk": "Risk (IoU < 0.5)",
              "llm": "VLM decides end\n(no ASP)", "const": "Constant\nextent", "hard": "Hard rule\n(no ASP)",
              "decided": "Share of decided zones (test)", "ok": "within ±3 s", "early": "early end", "late": "late / open"}}[LANG]
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
MODELS = [("Qwen3.5-4B", "q4b"), ("Qwen3.5-9B", "q9b"), ("Qwen3.8-27B", "q27b"), ("Gemma-4-E4B", "gemma4e4b"),
          ("LLaVA-OV-7B", "llavaov7b"), ("InternVL3.5-8B", "internvl35_8b"), ("Idefics3-8B", "idefics3")]


def style(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=200, facecolor=SURF)
    if LANG == "en":
        fig.savefig(os.path.join(OUT, name + ".pdf"), facecolor=SURF)


def fig_models(plt, nums):
    rows = []
    for name, tag in MODELS:
        a = T.load(f"vlm_alone_onto_{tag}_test")
        b = T.load("vlm_perc_text_q4b_test_v3" if tag == "q4b" else f"vlm_perc_text_{tag}_test")
        if a is None or b is None:
            continue
        rows.append((name, T.evaluate(a)["zone_iou_e2e"], T.evaluate(b)["zone_iou_e2e"]))
    rows.sort(key=lambda r: r[2])
    nums["models"] = rows
    fig, ax = plt.subplots(figsize=(6.4, 3.4), facecolor=SURF)
    style(ax)
    for i, (name, a, b) in enumerate(rows):
        ax.plot([a, b], [i, i], color=GRID, linewidth=2, zorder=1)
        ax.scatter([a], [i], s=60, color=BLUE, zorder=2, edgecolor=SURF, linewidth=2)
        ax.scatter([b], [i], s=60, color=ORANGE, zorder=2, edgecolor=SURF, linewidth=2)
        ax.text(b + 0.012, i, f"{b:.3f}", va="center", fontsize=8, color=INK2)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows], color=INK, fontsize=9)
    ax.set_xlim(-0.02, 0.65)
    ax.set_xlabel(TXT["iou"], color=INK2, fontsize=9)
    ax.scatter([], [], s=60, color=BLUE, label=TXT["alone"])
    ax.scatter([], [], s=60, color=ORANGE, label="VLM + perception + ASP")
    ax.legend(frameon=False, fontsize=8, loc="lower right", labelcolor=INK)
    fig.tight_layout()
    save(fig, "fig_models")
    plt.close(fig)


def coverage_risk(run):
    zone, nozone, ignore, applies, (lo, hi) = SC.golds_for("test")
    preds = [p for p in T.load(run) if p.get("start_s") is not None and lo - 5 <= p["start_s"] <= hi + 5
             and p.get("sign") in SC.SCOPE]
    preds = SC.drop_ignored(preds, ignore, keep=zone + nozone)
    res = vm.match_family(zone, [p for p in preds if p.get("sign") != "P.102"], 5.0)
    dec = []
    for m in res.matches:
        if m.status == "decided":
            z = m.pred["zone"]
            iou = zone_iou((z[0], z[1]), (m.gold["zone"][0], m.gold["zone"][1]), m.gold["clip_end"])
            dec.append((m.pred.get("confidence") or 0.0, iou))
    dec.sort(key=lambda d: -d[0])
    cov, risk = [], []
    for k in range(1, len(dec) + 1):
        cov.append(k / len(zone))
        risk.append(sum(i < 0.5 for _, i in dec[:k]) / k)
    return cov, risk


def fig_coverage_risk(plt, nums):
    fig, ax = plt.subplots(figsize=(4.8, 3.4), facecolor=SURF)
    style(ax)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    for name, run, col in (("VERDICT", "vlm_perc_text_q4b_test_v3", ORANGE), (TXT["rules"], "perc_rules_cls_test", BLUE)):
        c, r = coverage_risk(run)
        nums[f"coverage_risk_{run}"] = {"coverage": c, "risk": r}
        ax.plot(c, r, color=col, linewidth=2, label=name)
    ax.set_xlabel(TXT["cov"], color=INK2, fontsize=9)
    ax.set_ylabel(TXT["risk"], color=INK2, fontsize=9)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.legend(frameon=False, fontsize=8, labelcolor=INK)
    fig.tight_layout()
    save(fig, "fig_coverage_risk")
    plt.close(fig)


def fig_end_decision(plt, nums):
    rows = []
    for name, run in ((TXT["llm"], "llm_end_q4b_test"), (TXT["const"], "const_extent_test"),
                      (TXT["hard"], None), ("VERDICT\n(ASP)", "vlm_perc_text_q4b_test_v3")):
        e = T.evaluate(T.ablate(os.path.join(T.R, "vlm_perc_text_q4b_test_v3"), "no_asp")) if run is None else T.evaluate(T.load(run))
        ok, early = e["end_within_tol"] or 0.0, e["end_early"] or 0.0
        rows.append((name, ok, early, max(0.0, 1 - ok - early)))
    nums["end_decision"] = rows
    fig, ax = plt.subplots(figsize=(6.0, 3.0), facecolor=SURF)
    style(ax)
    for i, (name, ok, early, late) in enumerate(rows):
        left = 0
        for v, col in ((ok, AQUA), (early, ORANGE), (late, YELLOW)):
            ax.barh(i, v, left=left, color=col, height=0.6, edgecolor=SURF, linewidth=2)
            if v >= 0.08:
                ax.text(left + v / 2, i, f"{v:.0%}", ha="center", va="center", fontsize=8, color=INK)
            left += v
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows], color=INK, fontsize=8)
    ax.set_xlim(0, 1)
    ax.set_xlabel(TXT["decided"], color=INK2, fontsize=9)
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=col, label=lab) for lab, col in ((TXT["ok"], AQUA), (TXT["early"], ORANGE),
                                                                 (TXT["late"], YELLOW))]
    ax.legend(handles=handles, frameon=False, fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.18),
              labelcolor=INK)
    fig.tight_layout()
    save(fig, "fig_end_decision")
    plt.close(fig)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(OUT, exist_ok=True)
    nums = {}
    fig_models(plt, nums)
    fig_coverage_risk(plt, nums)
    fig_end_decision(plt, nums)
    json.dump(nums, open(os.path.join(OUT, "figures.json"), "w"), indent=1, default=str)
    print("figures ->", OUT)


if __name__ == "__main__":
    main()
