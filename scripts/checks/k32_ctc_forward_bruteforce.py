"""K3.2: CTC forward algorithm (as used for grammar MAP) equals brute-force summation over all alignments."""
import itertools
import numpy as np

def ctc_logp(logP, y_idx):
    ext = [0]
    for c in y_idx: ext += [c, 0]
    L, T = len(ext), logP.shape[0]
    a = np.full(L, -np.inf); a[0] = logP[0, 0]
    if L > 1: a[1] = logP[0, ext[1]]
    for t in range(1, T):
        prev = a.copy()
        s1 = np.concatenate([[-np.inf], prev[:-1]]); s2 = np.concatenate([[-np.inf, -np.inf], prev[:-2]])[:L]
        skip = np.array([k >= 2 and ext[k] != 0 and ext[k] != ext[k - 2] for k in range(L)])
        a = np.logaddexp(prev, s1); a = np.where(skip, np.logaddexp(a, s2), a) + logP[t, ext]
    return np.logaddexp(a[-1], a[-2]) if L > 1 else a[-1]

def collapse(path):
    out, prev = [], None
    for k in path:
        if k != prev and k != 0: out.append(k)
        prev = k
    return tuple(out)

rng = np.random.default_rng(0); worst = 0.0
for trial in range(200):
    T, C = rng.integers(1, 7), rng.integers(2, 5)
    P = rng.dirichlet(np.ones(C), size=T)
    brute = {}
    for path in itertools.product(range(C), repeat=T):
        y = collapse(path); brute[y] = brute.get(y, 0.0) + np.prod(P[np.arange(T), path])
    for y, p in brute.items():
        worst = max(worst, abs(np.exp(ctc_logp(np.log(P), list(y))) - p))
    assert abs(sum(brute.values()) - 1) < 1e-9
print(f"K3.2 worst |forward - brute force| = {worst:.2e}", "PASS" if worst < 1e-9 else "FAIL")
