"""Constrained CTC decoding on supplementary time-window signs (clip 18c8a616).

The v6 dictionary has CJK characters; on small or blurred crops greedy decoding emits them. Route-specific
alphabets mask the softmax before decoding (renormalised), which is exact CTC decoding restricted to that alphabet.
Usage: python scripts/checks/ppv6_constrained_check.py <dir with v6 small onnx + yml>
"""
import importlib.util, re, sys
import cv2, numpy as np
spec = importlib.util.spec_from_file_location("chk", "scripts/checks/ppv6_det_rec_check.py")
sys_argv = sys.argv[:]; sys.argv = [sys.argv[0], sys.argv[1]]
src = open("scripts/checks/ppv6_det_rec_check.py", encoding="utf-8").read().split('print("rec classes"')[0]
exec(src)                                   # reuse detect / recognize / chars / p_tilde definitions only
ALPHA = {"time": set("0123456789:-. h"), "digits": set("0123456789")}

def decode(P, route):
    keep = np.array([i == 0 or chars[i] in ALPHA[route] for i in range(len(chars))])
    Q = P * keep; Q /= Q.sum(1, keepdims=True)
    a = Q.argmax(1)
    return "".join(chars[k] for i, k in enumerate(a) if k and (i == 0 or k != a[i - 1])), Q

GRAM = re.compile(r"(\d{1,2})[:.h](\d{2})\s*-\s*(\d{1,2})[:.h](\d{2})")
truth = {"100002_0_f153.jpg": ["6:00-9:00", "16:00-19:00"], "100005_0_f176.jpg": ["9:00-16:00", "19:00-6:00"]}
base = "results/kaggle_small/out/results/work_small/rbv_test_18c8a616_792_clip_002_0009_0015_N/crops/"
for f, gt in truth.items():
    im = cv2.imread(base + f)
    for scale, stretch in ((3, 1.0), (3, 1.5), (3, 2.0)):
        big = cv2.resize(im, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        _, boxes = detect(big, limit=960)
        free, cons = [], []
        for b in boxes:
            c = big[b[1]:b[3], b[0]:b[2]]
            if c.shape[0] < 8 or c.shape[1] < 8: continue
            c = cv2.resize(c, None, fx=stretch, fy=1.0, interpolation=cv2.INTER_CUBIC)   # more CTC steps per glyph
            P, t = recognize(c); free.append(t)
            cons.append(decode(P, "time")[0].replace(" ", ""))
        parsed = ["%d:%s-%d:%s" % (int(m[0]), m[1], int(m[2]), m[3]) for m in (GRAM.search(t) for t in cons) if m]
        print(f"{f} x{scale} stretch{stretch}: free={free} | constrained={cons} | grammar={parsed} | truth={gt} | match={parsed == gt}")
