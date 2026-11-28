"""Feature-only ceilings and late fusion (LATENT_V3_RESEARCH.md, P0): what the perception features alone can do.

junction  logistic regression / gradient boosting on the 9x18 segmentation table + 2 cue flags -> AUROC on val / test
sign      governs-my-road from (a) probs + geometry, (b) + 1280-d crop embedding -> balanced accuracy on val / test
          ((b) - (a) tells whether the crop embedding carries information beyond probs + geometry)
late      for each VLM run with stored P(intersection): fused logit = logit(p_vlm) + w * logit(p_clf); w chosen on val
Train = train split + RoadBuddy; model selection on val; test reported once.

    python experiments/verdict/feature_ceiling.py --runs vlm_perc_text_q4b hub_text_rb2 hub_mlp_rb2 hub_enc_rb2
Writes experiments/verdict/feature_ceiling.json
"""
from __future__ import annotations

import argparse
import json
import math
import os

import numpy as np

H = "results/verdict/hub"


def load(split):
    z = np.load(os.path.join(H, split, "feats.npz"))
    f = {}
    for k in z.files:
        kind, i, n = k.split("|")
        f.setdefault((kind, i), {})[n] = z[k]
    S = [json.loads(l) for l in open(os.path.join(H, split, "samples.jsonl"))]
    return f, S


def junction_xy(f, S):
    X, y, ids = [], [], []
    for s in S:
        if s["kind"] != "junction":
            continue
        g = f[("j", s["id"])]
        X.append(np.concatenate([g["seq"].ravel(), g["flags"]]))
        y.append(None if s["target"] is None else int(s["target"] == "intersection"))
        ids.append(s["id"])
    return np.array(X), y, ids


def sign_xy(f, S, emb):
    X, y = [], []
    for s in S:
        if s["kind"] != "sign" or s["target"] is None:
            continue
        g = f[("s", s["id"])]
        parts = [g["probs"], g["geo"]] + ([g["crops"].mean(0)] if emb else [])
        X.append(np.concatenate(parts))
        y.append(int(json.loads(s["target"])["governs_my_road"] == "yes"))
    return np.array(X), np.array(y)


def auroc(y, p):
    pos = [q for t, q in zip(y, p) if t == 1]
    neg = [q for t, q in zip(y, p) if t == 0]
    if not pos or not neg:
        return None
    return round(sum((a > b) + 0.5 * (a == b) for a in pos for b in neg) / (len(pos) * len(neg)), 4)


def ba(y, p):
    tp = sum(t == 1 and q == 1 for t, q in zip(y, p)); fn = sum(t == 1 and q == 0 for t, q in zip(y, p))
    tn = sum(t == 0 and q == 0 for t, q in zip(y, p)); fp = sum(t == 0 and q == 1 for t, q in zip(y, p))
    return round(((tp / (tp + fn) if tp + fn else 0) + (tn / (tn + fp) if tn + fp else 0)) / 2, 4)


def logit(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def main():
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="*", default=[])
    a = ap.parse_args()
    D = {s: load(s) for s in ("train", "rb", "val", "test")}
    out = {}
    # junction ceiling
    Xtr = [junction_xy(*D["train"]), junction_xy(*D["rb"])]
    X = np.concatenate([x for x, y, _ in Xtr if len(x)]); Y = sum([y for _, y, _ in Xtr], [])
    keep = [i for i, t in enumerate(Y) if t is not None]
    X, Y = X[keep], np.array([Y[i] for i in keep])
    Xv, yv, idv = junction_xy(*D["val"]); Xt, yt, idt = junction_xy(*D["test"])
    best = None
    for name, mk in [(f"logreg C={c}", lambda c=c: make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=2000,
                                                                                                    class_weight="balanced")))
                     for c in (0.01, 0.1, 1.0)] + [("gbm", lambda: HistGradientBoostingClassifier(max_iter=200,
                                                   learning_rate=0.05, class_weight="balanced", random_state=0))]:
        m = mk().fit(X, Y)
        pv = m.predict_proba(Xv)[:, 1]
        av = auroc([t for t in yv if t is not None], [p for t, p in zip(yv, pv) if t is not None])
        if best is None or (av or 0) > best[1]:
            best = (name, av or 0, m)
    name, av, m = best
    pt = m.predict_proba(Xt)[:, 1]
    at = auroc([t for t in yt if t is not None], [p for t, p in zip(yt, pt) if t is not None])
    out["junction_feature_only"] = {"model": name, "train_n": int(len(Y)), "val_auroc": av, "test_auroc": at}
    pclf = {"val": dict(zip(idv, m.predict_proba(Xv)[:, 1])), "test": dict(zip(idt, pt))}
    # sign ceiling, with / without the crop embedding
    for emb in (False, True):
        Xs = np.concatenate([sign_xy(*D["train"], emb)[0], sign_xy(*D["rb"], emb)[0]])
        Ys = np.concatenate([sign_xy(*D["train"], emb)[1], sign_xy(*D["rb"], emb)[1]])
        ms = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000, class_weight="balanced")).fit(Xs, Ys)
        r = {}
        for sp in ("val", "test"):
            Xe, ye = sign_xy(*D[sp], emb)
            r[sp] = ba(list(ye), list(ms.predict(Xe)))
        out[f"sign_governs_feature_only{'_with_emb' if emb else ''}"] = {"train_n": int(len(Ys)), "val_ba": r["val"],
                                                                         "test_ba": r["test"]}
    # late fusion
    for run in a.runs:
        res = {}
        pv = {}
        for sp in ("val", "test"):
            f = os.path.join("results/verdict", f"{run}_{sp}_v3", "raw_junction.jsonl")      # zero-shot v3 first
            if not os.path.exists(f):
                f = os.path.join("results/verdict", f"{run}_{sp}", "raw_junction.jsonl")
            if os.path.exists(f) and '"p"' in open(f).readline():
                pv[sp] = {json.loads(l)["id"]: json.loads(l)["p"].get("intersection", 0.0) for l in open(f)}
        if "val" not in pv:
            continue
        lab = {"val": dict(zip(idv, yv)), "test": dict(zip(idt, yt))}

        def fused(sp, w):
            ids = [i for i, t in lab[sp].items() if t is not None and i in pv[sp]]
            return [lab[sp][i] for i in ids], [logit(pv[sp][i]) + w * logit(pclf[sp][i]) for i in ids]
        grid = {w: auroc(*fused("val", w)) for w in (0.0, 0.25, 0.5, 1.0, 2.0, 4.0)}
        w = max(grid, key=lambda k: (grid[k] or 0, -k))
        res = {"vlm_only_val": grid[0.0], "w_on_val": w, "fused_val": grid[w]}
        if "test" in pv:
            res["vlm_only_test"] = auroc(*fused("test", 0.0))
            res["fused_test"] = auroc(*fused("test", w))
        out[f"late_fusion_{run}"] = res
    json.dump(out, open("experiments/verdict/feature_ceiling.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
