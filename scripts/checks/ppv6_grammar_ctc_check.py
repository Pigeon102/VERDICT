"""Grammar-constrained MAP decoding with the exact CTC likelihood (forward algorithm).

y* = argmax_{y in G} log p_CTC(y | P), G = all strings the field can take (time window H:MM-H:MM, speed 5..120 step 5).
Greedy decoding collapses touching repeated glyphs ("00" -> "0"); the forward algorithm sums over every alignment,
so a grammar string that needs a blank between the zeros still gets its true probability.
Usage: python scripts/checks/ppv6_grammar_ctc_check.py <dir with v6 small onnx + yml>
"""
import itertools, sys
import cv2, numpy as np
src = open("scripts/checks/ppv6_det_rec_check.py", encoding="utf-8").read().split('print("rec classes"')[0]
exec(src)                                                     # detect, recognize, chars
IDX = {c: i for i, c in enumerate(chars)}

def ctc_logp(logP, y):
    """log p(y | x) for CTC, blank = 0. logP: (T, C) log-probabilities."""
    ext = [0]
    for ch in y: ext += [IDX[ch], 0]
    L, T = len(ext), logP.shape[0]
    a = np.full(L, -np.inf); a[0] = logP[0, 0]
    if L > 1: a[1] = logP[0, ext[1]]
    for t in range(1, T):
        prev = a.copy()
        s1 = np.concatenate([[-np.inf], prev[:-1]])
        s2 = np.concatenate([[-np.inf, -np.inf], prev[:-2]])[:L]
        skip = np.array([k >= 2 and ext[k] != 0 and ext[k] != ext[k - 2] for k in range(L)])
        a = np.logaddexp(prev, s1)
        a = np.where(skip, np.logaddexp(a, s2), a)
        a = a + logP[t, ext]
    return np.logaddexp(a[-1], a[-2]) if L > 1 else a[-1]

TIME = [f"{h1}:{m1}-{h2}:{m2}" for h1, h2 in itertools.product(range(24), range(24)) for m1 in ("00", "15", "30", "45") for m2 in ("00", "15", "30", "45")]
SPEED = [str(v) for v in range(5, 125, 5)]

def map_decode(P, grammar):
    logP = np.log(np.clip(P, 1e-12, 1))
    scores = np.array([ctc_logp(logP, y) for y in grammar])
    o = np.argsort(-scores)
    return grammar[o[0]], scores[o[0]] - scores[o[1]]          # best string, log-odds margin over the runner-up

base = "results/kaggle_small/out/results/work_small/"
cases = {"rbv_test_18c8a616_792_clip_002_0009_0015_N/crops/100002_0_f153.jpg": ["6:00-9:00", "16:00-19:00"],
         "rbv_test_18c8a616_792_clip_002_0009_0015_N/crops/100005_0_f176.jpg": ["9:00-16:00", "19:00-6:00"]}
ok = 0; n = 0
for f, gt in cases.items():
    big = cv2.resize(cv2.imread(base + f), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    _, boxes = detect(big, limit=960)
    got = []
    for b in boxes:
        c = big[b[1]:b[3], b[0]:b[2]]
        if c.shape[0] < 8 or c.shape[1] < 8: continue
        P, greedy = recognize(c)
        y, margin = map_decode(P, TIME)
        got.append(y); print(f"  {f.split('/')[-1]} box {b}: greedy={greedy!r} -> MAP={y!r} margin={margin:.2f} nats")
    n += len(gt); ok += sum(g == t for g, t in zip(got, gt))
    print(f"{f.split('/')[-1]}: {got} truth {gt}")
for f in ["7_0_f13.jpg", "10_0_f22.jpg", "12_0_f25.jpg"]:
    im = cv2.imread(base + "rbv_test_341c6494_1000_clip_005_0028_0035_Y/crops/" + f); h, w = im.shape[:2]
    P, greedy = recognize(im[int(.2*h):int(.8*h), int(.15*w):int(.85*w)])
    y, margin = map_decode(P, SPEED); n += 1; ok += y == "70"
    print(f"speed {f}: greedy={greedy!r} MAP={y!r} margin={margin:.2f}")
print(f"grammar-MAP correct {ok}/{n}")
