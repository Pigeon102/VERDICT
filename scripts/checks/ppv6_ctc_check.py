import sys, yaml, cv2, numpy as np, onnxruntime as ort
S = sys.argv[1]
d = yaml.safe_load(open(S + "/ppv6/tiny.yml", encoding="utf-8"))["PostProcess"]["character_dict"]
chars = ["<blank>"] + [str(c) for c in d] + [" "]
s = ort.InferenceSession(S + "/ppv6/tiny.onnx")
base = "results/kaggle_small/out/results/work_small/rbv_test_341c6494_1000_clip_005_0028_0035_Y/crops/"
for f in ["7_0_f13.jpg", "10_0_f22.jpg", "12_0_f25.jpg"]:
    im = cv2.imread(base + f); h, w = im.shape[:2]
    c = im[int(.2*h):int(.8*h), int(.15*w):int(.85*w)]
    W = max(16, int(round(48 * c.shape[1] / c.shape[0] / 8)) * 8)
    x = cv2.resize(c, (W, 48)).astype(np.float32) / 255.
    x = ((x - 0.5) / 0.5).transpose(2, 0, 1)[None]
    P = s.run(None, {"x": x})[0][0]
    a = P.argmax(1); txt = "".join(chars[k] for i, k in enumerate(a) if k != 0 and (i == 0 or k != a[i-1]))
    print(f, "in", x.shape, "out", P.shape, "dict+blank+space", len(chars), "row-sum", round(float(P.sum(1).min()), 5), round(float(P.sum(1).max()), 5), "greedy CTC ->", repr(txt))
