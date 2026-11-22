"""VietOCR (vgg_transformer) on the same line crops: free decoding, K3.3 hidden-state check, grammar MAP.

K3.3: the decoder hidden states taken at the input of transformer.fc reproduce the decoded tokens (argmax).
Grammar MAP: exact sequence log-likelihood log p(y|x) = sum_t log p(y_t | y_<t, x) by teacher forcing, for every y in G.
Usage: python scripts/checks/vietocr_check.py <v6 dir> <vgg_transformer.pth>
"""
import itertools, sys
import cv2, numpy as np, torch
from PIL import Image
from vietocr.tool.config import Cfg
from vietocr.tool.predictor import Predictor
from vietocr.tool.translate import process_input
src = open("scripts/checks/ppv6_det_rec_check.py", encoding="utf-8").read().split('print("rec classes"')[0]
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2]]; W_PATH = sys.argv[2]; sys.argv = sys.argv[:2]
exec(src)                                                   # v6 detect()
cfg = Cfg.load_config_from_name("vgg_transformer"); cfg["weights"] = W_PATH; cfg["device"] = "cpu"; cfg["cnn"]["pretrained"] = False
pred = Predictor(cfg); model, vocab = pred.model.eval(), pred.vocab
H = {}
model.transformer.fc.register_forward_hook(lambda m, i, o: H.__setitem__("hid", i[0].detach()))

def encode(img_bgr):
    x = process_input(Image.fromarray(img_bgr[:, :, ::-1]), cfg["dataset"]["image_height"], cfg["dataset"]["image_min_width"], cfg["dataset"]["image_max_width"])
    with torch.no_grad():
        mem = model.transformer.forward_encoder(model.cnn(x))
    return x, mem

def greedy(mem, max_len=40):
    ys = torch.tensor([[1]])                                # sos=1, eos=2
    with torch.no_grad():
        for _ in range(max_len):
            out, _ = model.transformer.forward_decoder(ys.T, mem)   # (N, L, V) per vietocr layout
            nxt = out[0, -1].argmax().item(); ys = torch.cat([ys, torch.tensor([[nxt]])], 1)
            if nxt == 2: break
        out, _ = model.transformer.forward_decoder(ys[:, :-1].T, mem)
    hid = H["hid"][0] if H["hid"].dim() == 3 else H["hid"]
    k33 = torch.equal(model.transformer.fc(hid).argmax(-1).flatten()[-(ys.shape[1] - 1):], ys[0, 1:])
    return vocab.decode(ys[0].tolist()), hid.shape, k33

def seq_logp(mem, cands, bs=256):
    out = []
    for i in range(0, len(cands), bs):
        enc = [[1] + vocab.encode(c)[1:-1] + [2] for c in cands[i:i + bs]]
        L = max(map(len, enc)); tgt = torch.zeros(len(enc), L, dtype=torch.long)
        for j, e in enumerate(enc): tgt[j, :len(e)] = torch.tensor(e)
        m = mem.repeat(1, len(enc), 1)
        with torch.no_grad():
            lo, _ = model.transformer.forward_decoder(tgt[:, :-1].T, m)
        lp = torch.log_softmax(lo, -1).gather(-1, tgt[:, 1:, None])[..., 0]
        mask = torch.zeros_like(lp)
        for j, e in enumerate(enc): mask[j, :len(e) - 1] = 1
        out += (lp * mask).sum(1).tolist()
    return np.array(out)

TIME = [f"{h1}:{m1} - {h2}:{m2}" for h1, h2 in itertools.product(range(24), range(24)) for m1 in ("00", "15", "30", "45") for m2 in ("00", "15", "30", "45")]
base = "results/kaggle_small/out/results/work_small/"
cases = {"rbv_test_18c8a616_792_clip_002_0009_0015_N/crops/100002_0_f153.jpg": ["6:00 - 9:00", "16:00 - 19:00"],
         "rbv_test_18c8a616_792_clip_002_0009_0015_N/crops/100005_0_f176.jpg": ["9:00 - 16:00", "19:00 - 6:00"],
         "rbv_test_18c8a616_792_clip_002_0009_0015_N/crops/100004_0_f96.jpg": None}
ok = n = 0
for f, gt in cases.items():
    big = cv2.resize(cv2.imread(base + f), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    _, boxes = detect(big, limit=960)
    for b in boxes:
        c = big[b[1]:b[3], b[0]:b[2]]
        if c.shape[0] < 8 or c.shape[1] < 8: continue
        x, mem = encode(c)
        txt, hshape, k33 = greedy(mem)
        line = f"  {f.split('/')[-1]} {b}: memory {tuple(mem.shape)} hidden {tuple(hshape)} K3.3={k33} free={txt!r}"
        if gt:
            s = seq_logp(mem, TIME); o = np.argsort(-s)
            line += f" MAP={TIME[o[0]]!r} margin={s[o[0]] - s[o[1]]:.2f}"
        print(line)
