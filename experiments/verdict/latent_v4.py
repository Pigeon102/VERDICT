"""Latent v4 (LATENT_V4_RESEARCH.md): per-perception adapters -> shared relational step with time / space encodings.

    python experiments/verdict/latent_v4.py r1        # gate R1, CPU -> experiments/verdict/latent_v4_r1.json

R1: does the spatio-temporal context of a junction candidate carry information for "is this the intersection"?
  (a) item      logistic regression on the candidate's own features (9x18 seg table + 2 cue flags)
  (b) handctx   (a) + 23 hand-written relational features (zone-owner sign, rank after it, neighbours, next sign)
  (c) relational the v4 relational module (adapters + type / time / space / role encodings + 2-layer transformer)
                 with an auxiliary head, i.e. stage A without the LLM; mean of 3 seeds
Protocol: labelled candidates of train + val pooled (144), 5-fold cross-validation grouped by clip, hyper-parameters
fixed in advance (no selection), out-of-fold AUROC; paired clip bootstrap (b)-(a), (c)-(a). Test: fit on train + val,
reported for information only.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
H = os.path.join(ROOT, "results/verdict/hub")
WIN = (-40.0, 20.0)
SIGN_D, JUNC_D = 5 + 15 + 6, 9 * 18 + 2


# ------------------------------------------------------------------------------------------------- data
def load_split(split):
    z = np.load(os.path.join(H, split, "feats.npz"))
    pz = np.load(os.path.join(H, split, "plate_feats.npz"))
    pk = json.load(open(os.path.join(H, split, "packets.json")))
    S = [json.loads(l) for l in open(os.path.join(H, split, "samples.jsonl"))]
    signs, juncs = [], []
    for e in pk["events"]:
        i = e["id"]
        if f"s|{i}|probs" not in z.files:
            continue
        pp = pz[f"{i}|probs"] if f"{i}|probs" in pz.files else np.zeros(6, np.float32)
        signs.append({"id": i, "chain": e["chain"], "clip": e["clip"], "t": e["pass_t"], "code": e["code"],
                      "x": np.concatenate([z[f"s|{i}|probs"], z[f"s|{i}|geo"], pp]).astype(np.float32),
                      "side": float(z[f"s|{i}|geo"][8] >= 0.5)})
    tgt = {s["id"]: s["target"] for s in S if s["kind"] == "junction"}
    for j in pk["junction_candidates"]:
        i = j["id"]
        if f"j|{i}|seq" not in z.files:
            continue
        juncs.append({"id": i, "chain": j["chain"], "clip": j["clip"], "t": j["t"],
                      "x": np.concatenate([z[f"j|{i}|seq"].ravel(), z[f"j|{i}|flags"]]).astype(np.float32),
                      "flags": z[f"j|{i}|flags"], "y": {"intersection": 1, "none": 0}.get(tgt.get(i))})
    return signs, juncs


def context(q, signs, juncs):
    """Items of the same chain in the window around q; the closest sign before q is the zone owner."""
    before = [s for s in signs if s["chain"] == q["chain"] and s["t"] < q["t"]]
    owner = max(before, key=lambda s: s["t"]) if before else None
    items = [("junc", q, "query")]
    if owner is not None:
        items.append(("sign", owner, "owner"))
    for s in signs:
        if s is not owner and s["chain"] == q["chain"] and WIN[0] <= s["t"] - q["t"] <= WIN[1]:
            items.append(("sign", s, "other"))
    for j in juncs:
        if j is not q and j["chain"] == q["chain"] and WIN[0] <= j["t"] - q["t"] <= WIN[1]:
            items.append(("junc", j, "other"))
    return owner, items[:24]


def handctx(q, signs, juncs):
    owner, _ = context(q, signs, juncs)
    same = sorted((j for j in juncs if j["chain"] == q["chain"]), key=lambda j: j["t"])
    f = []
    if owner is not None:
        dt = min(200.0, q["t"] - owner["t"])
        rank = sum(1 for j in same if owner["t"] < j["t"] < q["t"])
        f += [dt / 100, 1.0, rank / 5] + list(owner["x"][:5]) + [owner["side"]] + list(owner["x"][20:26])
    else:
        f += [2.0, 0.0, 0.0] + [0.0] * 5 + [0.0] + [0.0] * 6
    prev = [j for j in same if j["t"] < q["t"]]
    nxt = [j for j in same if j["t"] > q["t"]]
    f += [min(60.0, q["t"] - prev[-1]["t"]) / 60 if prev else 1.0, min(60.0, nxt[0]["t"] - q["t"]) / 60 if nxt else 1.0]
    f += [sum(1 for j in same if abs(j["t"] - q["t"]) <= 10 and j is not q) / 5]
    f += list(prev[-1]["flags"]) if prev else [0.0, 0.0]
    f += list(nxt[0]["flags"]) if nxt else [0.0, 0.0]
    later = [s for s in signs if s["chain"] == q["chain"] and 0 < s["t"] - q["t"] <= 60]
    f += [len([s for s in later if s["t"] - q["t"] <= 10]) / 3, (min(s["t"] for s in later) - q["t"]) / 60 if later else 1.0]
    return np.asarray(f, np.float32)


# ------------------------------------------------------------------------------------------------- relational module
def make_module(d=128):
    import torch
    import torch.nn as nn

    class Relational(nn.Module):
        def __init__(self):
            super().__init__()
            self.ad = nn.ModuleDict({"sign": nn.Sequential(nn.Linear(SIGN_D + 1, d), nn.GELU(), nn.Linear(d, d)),
                                     "junc": nn.Sequential(nn.Linear(JUNC_D, d), nn.GELU(), nn.Linear(d, d))})
            self.kind_emb = nn.Embedding(2, d)
            self.role = nn.Embedding(3, d)
            self.time = nn.Sequential(nn.Linear(16, d), nn.GELU(), nn.Linear(d, d))
            layer = nn.TransformerEncoderLayer(d, 4, 2 * d, dropout=0.1, batch_first=True, norm_first=True)
            self.enc = nn.TransformerEncoder(layer, 2)
            self.head = nn.Linear(d, 1)

        @staticmethod
        def tenc(dt):
            fr = torch.tensor([1, 2, 4, 8, 16, 32, 64, 128], dtype=torch.float32)
            a = dt[..., None] / fr
            return torch.cat([torch.sin(a), torch.cos(a)], -1)

        def forward(self, batch):
            outs = []
            for items in batch:                       # small sets: loop, no padding
                toks = []
                for kind, x, role, dt in items:
                    v = self.ad[kind](x) + self.kind_emb.weight[int(kind == "junc")] + self.role.weight[role] \
                        + self.time(self.tenc(dt))
                    toks.append(v)
                h = self.enc(torch.stack(toks)[None])[0]
                outs.append(self.head(h[0]))          # the query token is first
            return torch.cat(outs)
    return Relational()


def to_items(q, signs, juncs):
    import torch
    _, items = context(q, signs, juncs)
    out = []
    for kind, it, role in items:
        x = it["x"] if kind == "junc" else np.concatenate([it["x"], [it["side"]]]).astype(np.float32)
        out.append((kind, torch.tensor(x), {"query": 0, "owner": 1, "other": 2}[role],
                    torch.tensor(float(it["t"] - q["t"]))))
    return out


def fit_relational(train, epochs=60, seed=0):
    import torch
    torch.manual_seed(seed); random.seed(seed)
    m = make_module()
    # standardise junction / sign inputs with train statistics
    J = np.stack([x for its in train for k, x, _, _ in [(a, b.numpy(), c, d) for a, b, c, d in its[0]] if k == "junc"])
    Sg = [x for its in train for k, x, _, _ in [(a, b.numpy(), c, d) for a, b, c, d in its[0]] if k == "sign"]
    stats = {"junc": (J.mean(0), J.std(0) + 1e-3)}
    stats["sign"] = (np.stack(Sg).mean(0), np.stack(Sg).std(0) + 1e-3) if Sg else (0, 1)

    def norm(items):
        return [(k, (x - torch.tensor(stats[k][0], dtype=torch.float32)) / torch.tensor(stats[k][1], dtype=torch.float32), r, dt)
                for k, x, r, dt in items]
    data = [(norm(i), y) for i, y in train]
    pos = sum(y for _, y in data)
    w = torch.tensor((len(data) - pos) / max(1, pos))
    opt = torch.optim.AdamW(m.parameters(), lr=3e-4, weight_decay=0.05)
    for ep in range(epochs):
        m.train()
        random.shuffle(data)
        for b in range(0, len(data), 16):
            chunk = data[b:b + 16]
            logit = m([c[0] for c in chunk])
            y = torch.tensor([float(c[1]) for c in chunk])
            loss = torch.nn.functional.binary_cross_entropy_with_logits(logit, y, pos_weight=w)
            opt.zero_grad(); loss.backward(); opt.step()
    m.eval()
    return lambda items_list: torch.sigmoid(m([norm(i) for i in items_list])).detach().numpy()


def logreg(Xtr, ytr, Xev, C=0.1):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    m = make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=5000, class_weight="balanced"))
    m.fit(Xtr, ytr)
    return m.predict_proba(Xev)[:, 1]


def auroc(y, p):
    pos = [b for a, b in zip(y, p) if a]; neg = [b for a, b in zip(y, p) if not a]
    if not pos or not neg:
        return None
    return sum((a > b) + 0.5 * (a == b) for a in pos for b in neg) / (len(pos) * len(neg))


def r1(n_boot=2000):
    n_boot = n_boot or 2000
    sets = {}
    for sp in ("train", "val", "test"):
        signs, juncs = load_split(sp)
        rows = [j for j in juncs if j["y"] is not None]
        sets[sp] = [{"clip": q["clip"], "y": q["y"], "item": q["x"], "hand": np.concatenate([q["x"], handctx(q, signs, juncs)]),
                     "items": to_items(q, signs, juncs)} for q in rows]
    pool = sets["train"] + sets["val"]
    clips = sorted({r["clip"] for r in pool})
    rng = random.Random(0); rng.shuffle(clips)
    fold = {c: i % 5 for i, c in enumerate(clips)}
    oof = {"item": np.zeros(len(pool)), "hand": np.zeros(len(pool)), "relational": np.zeros(len(pool))}
    for k in range(5):
        tr = [i for i, r in enumerate(pool) if fold[r["clip"]] != k]
        ev = [i for i, r in enumerate(pool) if fold[r["clip"]] == k]
        ytr = [pool[i]["y"] for i in tr]
        for name in ("item", "hand"):
            oof[name][ev] = logreg(np.stack([pool[i][name] for i in tr]), ytr, np.stack([pool[i][name] for i in ev]))
        preds = [fit_relational([(pool[i]["items"], pool[i]["y"]) for i in tr], seed=s)([pool[i]["items"] for i in ev])
                 for s in range(3)]
        oof["relational"][ev] = np.mean(preds, 0)
    y = [r["y"] for r in pool]
    out = {"n_pool": len(pool), "n_pos": int(sum(y)), "n_clips": len(clips),
           "oof_auroc": {k: round(auroc(y, v), 4) for k, v in oof.items()}}
    by = {c: [i for i, r in enumerate(pool) if r["clip"] == c] for c in clips}
    brng = random.Random(1)
    for name in ("hand", "relational"):
        diffs = []
        for _ in range(n_boot):
            ids = [i for c in (brng.choice(clips) for _ in clips) for i in by[c]]
            yy = [y[i] for i in ids]
            a, b = auroc(yy, [oof[name][i] for i in ids]), auroc(yy, [oof["item"][i] for i in ids])
            if a is not None and b is not None:
                diffs.append(a - b)
        diffs.sort()
        out[f"{name}_minus_item"] = {"diff": round(out["oof_auroc"][name] - out["oof_auroc"]["item"], 4),
                                     "lo": round(diffs[int(0.025 * len(diffs))], 4),
                                     "hi": round(diffs[int(0.975 * len(diffs)) - 1], 4)}
    out["R1_pass"] = any(out[f"{n}_minus_item"]["lo"] > 0 for n in ("hand", "relational"))
    # test, information only
    te = sets["test"]; yte = [r["y"] for r in te]; ytr = [r["y"] for r in pool]
    test = {n: round(auroc(yte, logreg(np.stack([r[n] for r in pool]), ytr, np.stack([r[n] for r in te]))), 4)
            for n in ("item", "hand")}
    test["relational"] = round(auroc(yte, np.mean([fit_relational([(r["items"], r["y"]) for r in pool], seed=s)(
        [r["items"] for r in te]) for s in range(3)], 0)), 4)
    out["test_auroc_info_only"] = test
    out["n_test"] = len(te)
    json.dump(out, open(os.path.join(ROOT, "experiments/verdict/latent_v4_r1.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


# ------------------------------------------------------------------------------------------------- R1 for every question
# User 29/11: not only junctions. Same protocol for four questions whose answer can depend on spatio-temporal context:
#   junction   is this candidate the intersection that ends the zone              (binary, AUROC)
#   applies    does this sign govern ego's road                                    (binary, AUROC)
#   code       which code (P.102 / P.127 / P.130 / P.131a / other)                 (5 classes, accuracy)
#   duplicate  are two consecutive same-family sign events (<= 15 s apart) the same physical sign
#              (binary, AUROC; label from the gold matching: same gold key = 1, two different gold keys = 0)
CODES = ["P.102", "P.127", "P.130", "P.131a", "other"]
FAMILY = {"P.130": "stop", "P.131a": "stop"}


def _sign_ctx_items(q, signs, juncs, partner=None):
    """Context of a sign question: the sign (query), optionally its pair partner (role 1), the rest (role 2)."""
    items = [("sign", q, 0)]
    if partner is not None:
        items.append(("sign", partner, 1))
    for s in signs:
        if s is not q and s is not partner and s["chain"] == q["chain"] and WIN[0] <= s["t"] - q["t"] <= WIN[1]:
            items.append(("sign", s, 2))
    for j in juncs:
        if j["chain"] == q["chain"] and WIN[0] <= j["t"] - q["t"] <= WIN[1]:
            items.append(("junc", j, 2))
    return items[:24]


def _tensor_items(items, q):
    import torch
    out = []
    for kind, it, role in items:
        x = it["x"] if kind == "junc" else np.concatenate([it["x"], [it["side"]]]).astype(np.float32)
        out.append((kind, torch.tensor(x), role, torch.tensor(float(it["t"] - q["t"]))))
    return out


def _sign_hand(q, signs, juncs):
    same = sorted((s for s in signs if s["chain"] == q["chain"]), key=lambda s: s["t"])
    jj = sorted((j for j in juncs if j["chain"] == q["chain"]), key=lambda j: j["t"])
    prev = [s for s in same if s["t"] < q["t"]]; nxt = [s for s in same if s["t"] > q["t"]]
    pj = [j for j in jj if j["t"] < q["t"]]; nj = [j for j in jj if j["t"] > q["t"]]
    near = [s for s in same if s is not q and abs(s["t"] - q["t"]) <= 5]
    f = [min(60, q["t"] - prev[-1]["t"]) / 60 if prev else 1.0, min(60, nxt[0]["t"] - q["t"]) / 60 if nxt else 1.0,
         float(bool(prev) and prev[-1]["code"] == q["code"]), float(bool(nxt) and nxt[0]["code"] == q["code"]),
         len(near) / 3, float(np.mean([s["side"] for s in near])) if near else 0.5,
         min(60, q["t"] - pj[-1]["t"]) / 60 if pj else 1.0, min(60, nj[0]["t"] - q["t"]) / 60 if nj else 1.0]
    f += list(pj[-1]["flags"]) if pj else [0.0, 0.0]
    f += list(nj[0]["flags"]) if nj else [0.0, 0.0]
    return np.asarray(f, np.float32)


def _pair_vec(a, b):
    ga, gb = a["x"][5:20], b["x"][5:20]
    return np.concatenate([a["x"], b["x"], [b["t"] - a["t"], abs(gb[0] - ga[8]), abs(gb[1] - ga[9]),
                                            gb[3] / max(1e-3, ga[11]), float(a["code"] == b["code"]), a["side"], b["side"]]]).astype(np.float32)


def task_rows(split):
    signs, juncs = load_split(split)
    S = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(H, split, "samples.jsonl"))}
    rows = {"junction": [], "applies": [], "code": [], "duplicate": []}
    for q in juncs:
        if q["y"] is not None:
            rows["junction"].append({"clip": q["clip"], "y": q["y"], "item": q["x"],
                                     "hand": np.concatenate([q["x"], handctx(q, signs, juncs)]),
                                     "items": to_items(q, signs, juncs)})
    for q in signs:
        s = S.get(q["id"])
        if not s or not s.get("target"):
            continue
        t = json.loads(s["target"])
        x = np.concatenate([q["x"], [q["side"]]]).astype(np.float32)
        base = {"clip": q["clip"], "item": x, "hand": np.concatenate([x, _sign_hand(q, signs, juncs)]),
                "items": _tensor_items(_sign_ctx_items(q, signs, juncs), q)}
        rows["applies"].append({**base, "y": int(t["governs_my_road"] == "yes")})
        rows["code"].append({**base, "y": CODES.index(t["code"]) if t["code"] in CODES else 4})
    gk = {i: s.get("gold_key") for i, s in S.items() if s["kind"] == "sign"}
    fam = lambda c: FAMILY.get(c, c)
    same = {}
    for s in signs:
        same.setdefault(s["chain"], []).append(s)
    for ch, ss in same.items():
        ss.sort(key=lambda s: s["t"])
        for i, b in enumerate(ss):
            for a in ss[max(0, i - 3):i]:
                if fam(a["code"]) != fam(b["code"]) or not 0 < b["t"] - a["t"] <= 15:
                    continue
                ka, kb = gk.get(a["id"]), gk.get(b["id"])
                if not ka or not kb:
                    continue
                rows["duplicate"].append({"clip": b["clip"], "y": int(ka == kb), "item": _pair_vec(a, b),
                                          "hand": np.concatenate([_pair_vec(a, b), _sign_hand(b, signs, juncs)]),
                                          "items": _tensor_items(_sign_ctx_items(b, signs, juncs, partner=a), b)})
    return rows


def fit_relational_mc(train, n_out, epochs=60, seed=0):
    """fit_relational for any number of outputs (1 = binary, >1 = classes)."""
    import torch
    torch.manual_seed(seed); random.seed(seed)
    m = make_module()
    m.head = torch.nn.Linear(m.head.in_features, n_out)
    feats = {"junc": [], "sign": []}
    for its, _ in train:
        for k, x, _, _ in its:
            feats[k].append(x.numpy())
    stats = {k: ((np.stack(v).mean(0), np.stack(v).std(0) + 1e-3) if v else (0.0, 1.0)) for k, v in feats.items()}

    def norm(items):
        return [(k, (x - torch.tensor(stats[k][0], dtype=torch.float32)) / torch.tensor(stats[k][1], dtype=torch.float32), r, dt)
                for k, x, r, dt in items]

    def fwd(batch):
        outs = []
        for items in batch:
            toks = [m.ad[k](x) + m.kind_emb.weight[int(k == "junc")] + m.role.weight[r] + m.time(m.tenc(dt))
                    for k, x, r, dt in items]
            outs.append(m.head(m.enc(torch.stack(toks)[None])[0][0]))
        return torch.stack(outs)
    data = [(norm(i), y) for i, y in train]
    ys = [y for _, y in data]
    if n_out == 1:
        pos = sum(ys); w = torch.tensor((len(ys) - pos) / max(1, pos))
    else:
        cnt = np.bincount(ys, minlength=n_out) + 1; cw = torch.tensor(len(ys) / (n_out * cnt), dtype=torch.float32)
    opt = torch.optim.AdamW(m.parameters(), lr=3e-4, weight_decay=0.05)
    for ep in range(epochs):
        m.train(); random.shuffle(data)
        for b in range(0, len(data), 16):
            chunk = data[b:b + 16]
            out = fwd([c[0] for c in chunk])
            if n_out == 1:
                loss = torch.nn.functional.binary_cross_entropy_with_logits(out[:, 0], torch.tensor([float(c[1]) for c in chunk]), pos_weight=w)
            else:
                loss = torch.nn.functional.cross_entropy(out, torch.tensor([c[1] for c in chunk]), weight=cw)
            opt.zero_grad(); loss.backward(); opt.step()
    m.eval()

    def pred(items_list):
        with torch.no_grad():
            o = fwd([norm(i) for i in items_list])
        return torch.sigmoid(o[:, 0]).numpy() if n_out == 1 else torch.softmax(o, -1).numpy()
    return pred


def _lr(Xtr, ytr, Xev, multi):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    m = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=5000, class_weight="balanced"))
    m.fit(Xtr, ytr)
    p = m.predict_proba(Xev)
    if multi:                                   # align columns to all classes
        full = np.zeros((len(Xev), len(CODES)))
        full[:, m.classes_] = p
        return full
    return p[:, 1]


def r1_all(n_boot=2000, tasks=("junction", "applies", "code", "duplicate")):
    sets = {sp: task_rows(sp) for sp in ("train", "val", "test")}
    res = {}
    for task in tasks:
        multi = task == "code"
        metric = (lambda y, p: float(np.mean(np.argmax(p, 1) == np.asarray(y)))) if multi else auroc
        pool = sets["train"][task] + sets["val"][task]
        te = sets["test"][task]
        y = [r["y"] for r in pool]
        if len(set(y)) < 2:
            res[task] = {"n_pool": len(pool), "skipped": "one class"}; continue
        clips = sorted({r["clip"] for r in pool})
        rng = random.Random(0); rng.shuffle(clips)
        fold = {c: i % 5 for i, c in enumerate(clips)}
        shape = (len(pool), len(CODES)) if multi else (len(pool),)
        oof = {n: np.zeros(shape) for n in ("item", "hand", "relational")}
        for k in range(5):
            tr = [i for i, r in enumerate(pool) if fold[r["clip"]] != k]
            ev = [i for i, r in enumerate(pool) if fold[r["clip"]] == k]
            if not ev or len({pool[i]["y"] for i in tr}) < 2:
                continue
            ytr = [pool[i]["y"] for i in tr]
            for n in ("item", "hand"):
                oof[n][ev] = _lr(np.stack([pool[i][n] for i in tr]), ytr, np.stack([pool[i][n] for i in ev]), multi)
            oof["relational"][ev] = np.mean([fit_relational_mc([(pool[i]["items"], pool[i]["y"]) for i in tr],
                                                               len(CODES) if multi else 1, seed=s)([pool[i]["items"] for i in ev])
                                             for s in range(3)], 0)
        r = {"n_pool": len(pool), "class_counts": np.bincount(y).tolist(), "n_clips": len(clips),
             "oof": {n: round(metric(y, v), 4) for n, v in oof.items()}}
        by = {c: [i for i, rr in enumerate(pool) if rr["clip"] == c] for c in clips}
        brng = random.Random(1)
        for n in ("hand", "relational"):
            diffs = []
            for _ in range(n_boot):
                ids = [i for c in (brng.choice(clips) for _ in clips) for i in by[c]]
                yy = [y[i] for i in ids]
                a_, b_ = metric(yy, oof[n][ids]), metric(yy, oof["item"][ids])
                if a_ is not None and b_ is not None:
                    diffs.append(a_ - b_)
            diffs.sort()
            r[f"{n}_minus_item"] = {"diff": round(r["oof"][n] - r["oof"]["item"], 4),
                                    "lo": round(diffs[int(0.025 * len(diffs))], 4), "hi": round(diffs[int(0.975 * len(diffs)) - 1], 4)}
        r["R1_pass"] = any(r[f"{n}_minus_item"]["lo"] > 0 for n in ("hand", "relational"))
        yte = [rr["y"] for rr in te]
        if te and len(set(yte)) > 1:
            r["test_info_only"] = {n: round(metric(yte, _lr(np.stack([rr[n] for rr in pool]), y, np.stack([rr[n] for rr in te]), multi)), 4)
                                   for n in ("item", "hand")}
            r["test_info_only"]["relational"] = round(metric(yte, np.mean([fit_relational_mc(
                [(rr["items"], rr["y"]) for rr in pool], len(CODES) if multi else 1, seed=s)([rr["items"] for rr in te])
                for s in range(3)], 0)), 4)
            r["n_test"] = len(te)
        res[task] = r
        print(task, json.dumps(r), flush=True)
    fp = os.path.join(ROOT, "experiments/verdict/latent_v4_r1_all.json")
    old = json.load(open(fp)) if os.path.exists(fp) else {}
    json.dump({**old, **res}, open(fp, "w"), indent=1)          # merge: a run with --tasks keeps the other tasks


# ------------------------------------------------------------------------------------------------- (A) merger end to end
def merge_eval(thr=0.5, seeds=3):
    """Use the 'same physical sign?' model (passed R1) as the event merger instead of P7's rule, then re-assemble the
    main system's stored answers (vlm_perc_text_q4b_test_v3 = abl_full_test) and score it. Fixed threshold 0.5, chosen in
    advance. Variants: no merge (main system), item-only logistic merge, relational merge, gold merge (upper bound)."""
    import shutil
    sys.path.insert(0, os.path.join(ROOT, "src")); sys.path.insert(0, os.path.join(ROOT, "scripts"))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import make_tables as T
    import run_vlm_perception as RV
    from verdict.sv import vlm_window as W
    tr = task_rows("train")["duplicate"] + task_rows("val")["duplicate"]
    signs, juncs = load_split("test")
    S = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(H, "test", "samples.jsonl"))}
    gk = {i: s.get("gold_key") for i, s in S.items() if s["kind"] == "sign"}
    fam = lambda c: FAMILY.get(c, c)
    pairs = []
    by = {}
    for s in signs:
        by.setdefault(s["chain"], []).append(s)
    for ss in by.values():
        ss.sort(key=lambda s: s["t"])
        for i in range(1, len(ss)):
            a, b = ss[i - 1], ss[i]
            if fam(a["code"]) == fam(b["code"]) and 0 < b["t"] - a["t"] <= 15:
                pairs.append({"a": a["id"], "b": b["id"], "item": _pair_vec(a, b),
                              "items": _tensor_items(_sign_ctx_items(b, signs, juncs, partner=a), b),
                              "gold": (int(gk.get(a["id"]) == gk.get(b["id"])) if gk.get(a["id"]) and gk.get(b["id"]) else None)})
    ytr = [r["y"] for r in tr]
    p_item = _lr(np.stack([r["item"] for r in tr]), ytr, np.stack([p["item"] for p in pairs]), False)
    p_rel = np.mean([fit_relational_mc([(r["items"], r["y"]) for r in tr], 1, seed=s)([p["items"] for p in pairs])
                     for s in range(seeds)], 0)
    d = os.path.join(ROOT, "results/verdict/abl_full_test")
    pk = json.load(open(os.path.join(d, "packets.json")))
    thr_j = json.load(open(os.path.join(d, "thr.json")))["thr"]
    forms = {}
    for l in open(os.path.join(d, "raw_sign.jsonl")):
        r = json.loads(l)
        forms[r["id"]] = W.parse_json(r["answer"]) or {}
    pint = {json.loads(l)["id"]: json.loads(l)["p"] for l in open(os.path.join(d, "raw_junction.jsonl"))}
    conf = RV.junction_events(pk["junction_candidates"], pint, thr_j)

    def merged_events(merge_set):
        ev = {e["id"]: dict(e) for e in pk["events"]}
        parent = {}
        for a, b in sorted(merge_set, key=lambda x: ev[x[1]]["pass_t"]):
            ra = parent.get(a, a)
            if ra not in ev or b not in ev:
                continue
            ev[ra]["last_t"] = max(ev[ra]["last_t"], ev[b]["last_t"])
            ev[ra]["pass_t"] = max(ev[ra]["pass_t"], ev[b]["pass_t"])
            ev[ra]["score"] = max(ev[ra]["score"], ev[b]["score"])
            parent[b] = ra
            del ev[b]
        return list(ev.values())

    tmp = os.path.join(ROOT, "results/verdict/_merge_tmp")
    out, md = {}, []
    base = T.evaluate(T.load("vlm_perc_text_q4b_test_v3"))
    variants = {"không nối (hệ chính)": set(),
                "nối bằng logistic chỉ dùng cặp": {(p["a"], p["b"]) for p, q in zip(pairs, p_item) if q >= thr},
                "nối bằng bước quan hệ v4": {(p["a"], p["b"]) for p, q in zip(pairs, p_rel) if q >= thr},
                "nối theo nhãn vàng (trần)": {(p["a"], p["b"]) for p in pairs if p["gold"] == 1}}
    lab = [i for i, p in enumerate(pairs) if p["gold"] is not None]
    for name, ms in variants.items():
        shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
        preds = RV.assemble(merged_events(ms), forms, conf, tmp)
        e = T.evaluate(preds)
        pb = T.paired_runs([(e["_rows"], base["_rows"])], "iou")
        right = sum(1 for i in lab if (pairs[i]["a"], pairs[i]["b"]) in ms and pairs[i]["gold"] == 1)
        wrong = sum(1 for i in lab if (pairs[i]["a"], pairs[i]["b"]) in ms and pairs[i]["gold"] == 0)
        out[name] = {"merges": len(ms), "merges_right": right, "merges_wrong": wrong,
                     **{k: e[k] for k in ("recall", "precision", "zone_iou_e2e", "end_early", "code_acc_matched", "false_zones")},
                     "iou_vs_main": pb}
        md.append(f"| {name} | {len(ms)} | {right} / {wrong} | {e['recall']:.3f} | {e['precision']:.3f} | {e['zone_iou_e2e']:.3f} | "
                  f"{T.fmt_pb(pb) if name != 'không nối (hệ chính)' else '–'} | {e['false_zones']} |")
    lab_auc = {"item": auroc([pairs[i]["gold"] for i in lab], [p_item[i] for i in lab]),
               "relational": auroc([pairs[i]["gold"] for i in lab], [p_rel[i] for i in lab])}
    out["test_pairs"] = {"all": len(pairs), "labelled": len(lab), "auroc_labelled": lab_auc, "threshold": thr}
    json.dump(out, open(os.path.join(ROOT, "experiments/verdict/latent_v4_merge.json"), "w"), indent=1, default=str)
    head = ["## (A) Bộ \"cùng một biển?\" làm bộ nối mốc biển (test, lắp ráp lại câu trả lời đã lưu của hệ chính)", "",
            f"{len(pairs)} cặp mốc liên tiếp cùng họ ≤ 15 s; {len(lab)} cặp có nhãn; ngưỡng 0,5 đặt trước. AUROC trên cặp có nhãn: "
            f"logistic {lab_auc['item']:.3f}, bước quan hệ {lab_auc['relational']:.3f}.", "",
            "| Biến thể | Số lần nối | Nối đúng / nhầm (cặp có nhãn) | Recall | Precision | Zone IoU đầu–cuối | Δ IoU so với hệ chính [CI95] | Vùng sai |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    open(os.path.join(ROOT, "experiments/verdict/LATENT_V4_MERGE.md"), "w", encoding="utf-8").write("\n".join(head + md) + "\n")
    print("\n".join(head + md))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["r1", "r1_all", "merge_eval"])
    ap.add_argument("--tasks", nargs="*", default=["junction", "applies", "code", "duplicate"])
    a = ap.parse_args()
    if a.cmd == "merge_eval":
        merge_eval()
    else:
        r1(None) if a.cmd == "r1" else r1_all(tasks=tuple(a.tasks))
