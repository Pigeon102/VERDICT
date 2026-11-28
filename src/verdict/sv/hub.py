"""Latent hub v2 (experiments/verdict/LATENT_HUB_RESEARCH.md): perception experts -> soft tokens for the VLM.

Per expert:  element tokens (LN -> Linear -> GELU -> Linear to D, + learned type / position embeddings)
             -> 2-layer pre-LN transformer encoder (D=256, 4 heads, FFN 512, dropout 0.1)
             -> K learned queries, 1 cross-attention layer (Qwen-VL style pooler, miniature)
             -> Linear(D -> hidden) -> LayerNorm (no affine) scaled to the LLM's mean embedding-row norm
             -> x learnable gate (init 0.1)
             (+ for the sign expert, the v1 "summary" MLP token from probs + mean embedding)
A whole expert can be dropped (p_drop) and replaced by learned null tokens: regularises training and makes the
"null tokens at test" control in-distribution. `kind="mlp"` builds the v1 MLP hub with the same K, for the
MLP-vs-encoder control.

Feature formats (numpy, per item):
  sign      {"crops": (n<=4, 1280), "geo": (15,), "probs": (5,)}
  junction  {"seq": (9, 18), "flags": (2,)}
  traffic   {"tracks": (m<=16, 12)}  (optional expert, P7)
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional

import numpy as np

try:
    import torch
    import torch.nn as nn
except ImportError:          # the module is importable without torch (docs, tests of the numpy side)
    torch, nn = None, None

D = 256
K = {"sign": 2, "junction": 2, "traffic": 4}
PLACEHOLDER = {"sign": "<|perc_sign|>", "junction": "<|perc_junc|>", "traffic": "<|perc_traf|>"}


def n_tokens(expert: str, kind: str = "encoder") -> int:
    return K[expert] + (1 if expert == "sign" else 0)


def _mlp(i, o):
    return nn.Sequential(nn.LayerNorm(i), nn.Linear(i, o), nn.GELU(), nn.Linear(o, o))


class ExpertEncoder(nn.Module if nn else object):
    """Elements of one or more types -> K pooled tokens in D."""

    def __init__(self, elem_dims: Dict[str, int], k: int, max_len: int = 16, kind: str = "encoder"):
        super().__init__()
        self.kind = kind
        self.embed = nn.ModuleDict({t: _mlp(d, D) for t, d in elem_dims.items()})
        self.type_emb = nn.ParameterDict({t: nn.Parameter(torch.zeros(D)) for t in elem_dims})
        self.pos_emb = nn.Parameter(torch.randn(max_len, D) * 0.02)
        if kind == "encoder":
            layer = nn.TransformerEncoderLayer(D, 4, 512, dropout=0.1, batch_first=True, norm_first=True)
            self.enc = nn.TransformerEncoder(layer, 2)
            self.queries = nn.Parameter(torch.randn(k, D) * 0.02)
            self.xattn = nn.MultiheadAttention(D, 4, dropout=0.1, batch_first=True)
            self.post = nn.LayerNorm(D)
        else:                                   # v1-style: mean of element embeddings -> MLP -> K tokens
            self.head = nn.Sequential(nn.Linear(D, 1024), nn.GELU(), nn.Linear(1024, k * D))
        self.k = k

    def forward(self, elems: Dict[str, "torch.Tensor"]) -> "torch.Tensor":
        """elems: type -> (n_t, d_t). Returns (k, D)."""
        toks = [self.embed[t](x) + self.type_emb[t] for t, x in elems.items() if x.shape[0] > 0]
        x = torch.cat(toks, 0)
        x = x + self.pos_emb[: x.shape[0]]
        if self.kind == "encoder":
            h = self.enc(x[None])
            q, _ = self.xattn(self.queries[None], h, h)
            return self.post(q[0] + self.queries)
        return self.head(x.mean(0)).view(self.k, D)


class Hub(nn.Module if nn else object):
    def __init__(self, hidden: int, emb_norm: float, experts: List[str], kind: str = "encoder", p_drop: float = 0.25):
        super().__init__()
        dims = {"sign": {"crop": 1280, "geo": 15, "probs": 5}, "junction": {"frame": 18, "flags": 2},
                "traffic": {"track": 12}}
        self.experts = experts
        self.enc = nn.ModuleDict({e: ExpertEncoder(dims[e], K[e], kind=kind) for e in experts})
        self.out = nn.ModuleDict({e: nn.Linear(D, hidden) for e in experts})
        self.summary = nn.Sequential(nn.LayerNorm(1285), nn.Linear(1285, 1024), nn.GELU(), nn.Linear(1024, hidden)) \
            if "sign" in experts else None
        self.null = nn.ParameterDict({e: nn.Parameter(torch.randn(n_tokens(e), hidden) * 0.02) for e in experts})
        self.gate = nn.ParameterDict({e: nn.Parameter(torch.tensor(0.1)) for e in experts})
        self.scale = emb_norm / math.sqrt(hidden)        # LayerNorm output has norm ~sqrt(hidden)
        self.hidden, self.p_drop = hidden, p_drop

    def _norm(self, x):
        return nn.functional.layer_norm(x, (self.hidden,)) * self.scale

    def tokens(self, expert: str, feat: Dict[str, np.ndarray], device, dtype, mode: str = "normal") -> "torch.Tensor":
        """mode: normal | null (expert removed) | train (expert dropout with p_drop)."""
        if mode == "null" or (mode == "train" and torch.rand(()) < self.p_drop):
            return self.null[expert].to(dtype)
        t = lambda a: torch.as_tensor(np.asarray(a, dtype=np.float32), device=device)
        if expert == "sign":
            elems = {"crop": t(feat["crops"]).reshape(-1, 1280), "geo": t(feat["geo"])[None], "probs": t(feat["probs"])[None]}
        elif expert == "junction":
            elems = {"frame": t(feat["seq"]), "flags": t(feat["flags"])[None]}
        else:
            elems = {"track": t(feat["tracks"]).reshape(-1, 12)}
        z = self.enc[expert](elems)
        out = self._norm(self.out[expert](z)) * self.gate[expert]
        if expert == "sign":
            summ = torch.cat([t(feat["probs"]), t(feat["crops"]).reshape(-1, 1280).mean(0)])
            out = torch.cat([out, self._norm(self.summary(summ))[None] * self.gate[expert]], 0)
        return out.to(dtype)


class Injector:
    """Forward hook on the LLM input embeddings: replaces each expert's placeholder rows with the hub tokens
    prepared for the current sample (set .pending = {expert: (n, hidden) tensor} before the forward)."""

    def __init__(self, model, tokenizer):
        self.ids = {e: tokenizer.convert_tokens_to_ids(p) for e, p in PLACEHOLDER.items()}
        self.pending: Optional[Dict[str, "torch.Tensor"]] = None
        model.get_input_embeddings().register_forward_hook(self._hook)

    def _hook(self, module, inputs, output):
        if not self.pending:
            return output
        ids = inputs[0]
        out = None
        for e, toks in self.pending.items():
            mask = ids == self.ids[e]
            n = int(mask.sum())
            if n == 0:
                continue
            if out is None:
                out = output.clone()
            out[mask] = toks[:n].to(output.dtype)
        return output if out is None else out


def serialise(expert: str, feat: Dict[str, np.ndarray], class_names=("P.102", "P.127", "P.130", "P.131a", "other")) -> str:
    """Text-serialised perception: the SAME information the latent channel receives, as rounded text (v2, 29/11).
    v1 wrote only the middle junction frame and a few sign numbers, so "latent vs text" confounded channel and
    information (LATENT_V3_RESEARCH.md). The 1280-d crop embedding has no faithful text form and is not written; it is
    tested separately (feature-only classifier) before being credited to the latent channel."""
    if expert == "sign":
        p, g = np.asarray(feat["probs"]), np.asarray(feat["geo"])
        boxes = [(name, g[4 * i:4 * i + 4]) for i, name in enumerate(("first sighting", "closest view", "last sighting"))]
        side = "right" if g[8] >= 0.5 else "left"
        return ("classifier probabilities: " + ", ".join(f"{class_names[i]} {p[i]:.2f}" for i in range(len(p))) + "; "
                + "; ".join(f"{n}: x={b[0]:.3f} y={b[1]:.3f} w={b[2]:.4f} h={b[3]:.4f}" for n, b in boxes)
                + f"; derived: {side} side, horizontal drift {g[8] - g[0]:+.3f}, vertical drift {g[9] - g[1]:+.3f}, "
                  f"size growth x{(g[11] / g[3]) if g[3] > 0 else 0:.1f}; visible {g[12] * 10:.1f} s; "
                  f"{int(round(g[13] * 50))} detections; detector score {g[14]:.2f}")
    if expert == "junction":
        s = np.asarray(feat["seq"])
        cols = ("xwalk", "Ldrv1", "Lcurb1", "Rdrv1", "Rcurb1", "width1", "Ldrv2", "Lcurb2", "Rdrv2", "Rcurb2", "width2",
                "Ldrv3", "Lcurb3", "Rdrv3", "Rcurb3", "width3", "light", "gantry")
        head = ("segmentation table, 9 frames 0.4 s apart (row 0 = 1.6 s before, row 4 = the moment, row 8 = 1.6 s after);"
                " 1/2/3 = far/mid/near road band; drv = road surface at the image edge, curb = curb or sidewalk:\n"
                + "frame " + " ".join(cols))
        rows = [f"{i - 4:+d} " + " ".join(f"{v:.2f}" for v in r) for i, r in enumerate(s)]
        f = np.asarray(feat["flags"])
        return head + "\n" + "\n".join(rows) + f"\ncues: crosswalk {int(f[0])}, side opening {int(f[1])}"
    return f"{len(np.asarray(feat['tracks']))} tracked road users near the sign"


# ------------------------------------------------------------------------------------------- latent v3 (29/11)
class JunctionAdapterV3(nn.Module if nn else object):
    """LATENT_V3_RESEARCH.md: only the junction temporal pattern goes through the latent channel (signs: matched text).
    Flattened 9x18 table + 2 flags -> MLP -> K_V3 tokens, LayerNorm scaled to the embedding norm, gate init 0.1.
    Mid-layer injection: the same tokens are added again to the hidden states at the placeholder positions of the given
    decoder layers, each through its own zero-initialised scalar gate (DeepStack / LLaMA-Adapter-style residual)."""

    K_V3 = 2

    def __init__(self, hidden: int, emb_norm: float, layers=(11, 15, 19), d_in: int = 9 * 18 + 2):
        super().__init__()
        self.mlp = nn.Sequential(nn.LayerNorm(d_in), nn.Linear(d_in, 512), nn.GELU(), nn.Dropout(0.1),
                                 nn.Linear(512, self.K_V3 * hidden))
        self.null = nn.Parameter(torch.randn(self.K_V3, hidden) * 0.02)
        self.gate_in = nn.Parameter(torch.tensor(0.1))
        self.layer_gates = nn.ParameterDict({str(l): nn.Parameter(torch.zeros(())) for l in layers})
        self.scale = emb_norm / math.sqrt(hidden)
        self.hidden = hidden

    def tokens(self, feat, device, dtype, mode="normal", p_drop=0.0):
        if mode == "null" or (mode == "train" and torch.rand(()) < p_drop):
            return self.null.to(dtype)
        x = torch.as_tensor(np.concatenate([np.asarray(feat["seq"], np.float32).ravel(),
                                            np.asarray(feat["flags"], np.float32)]), device=device)
        z = self.mlp(x).view(self.K_V3, self.hidden)
        return (nn.functional.layer_norm(z, (self.hidden,)) * self.scale).to(dtype)


class LayerInjector:
    """Forward hooks on decoder layers: hidden[placeholder positions] += gate_l * tokens (tokens set per sample)."""

    def __init__(self, model, tokenizer, adapter: "JunctionAdapterV3", placeholder: str):
        import re
        self.id = tokenizer.convert_tokens_to_ids(placeholder)
        self.adapter, self.tokens, self.mask = adapter, None, None
        model.get_input_embeddings().register_forward_hook(self._embed_hook)
        n = 0
        for name, mod in model.named_modules():
            m = re.search(r"language_model\.layers\.(\d+)$", name)
            if m and m.group(1) in adapter.layer_gates:
                mod.register_forward_hook(self._make_layer_hook(m.group(1)))
                n += 1
        assert n == len(adapter.layer_gates), f"found {n} of {len(adapter.layer_gates)} injection layers"

    def _embed_hook(self, module, inputs, output):
        if self.tokens is None:
            self.mask = None
            return output
        ids = inputs[0]
        if ids.shape[1] == 1:                    # generation steps after the prompt: nothing to inject
            self.mask = None
            return output
        self.mask = ids == self.id
        n = int(self.mask.sum())
        if n == 0:
            return output
        out = output.clone()
        out[self.mask] = (self.tokens[:n] * self.adapter.gate_in).to(output.dtype)
        return out

    def _make_layer_hook(self, layer):
        def hook(module, inputs, output):
            if self.tokens is None or self.mask is None:
                return output
            h = output[0] if isinstance(output, tuple) else output
            if h.shape[1] != self.mask.shape[1]:
                return output
            n = int(self.mask.sum())
            if n == 0:
                return output
            h = h.clone()
            h[self.mask] = h[self.mask] + (self.adapter.layer_gates[layer] * self.tokens[:n]).to(h.dtype)
            return (h,) + tuple(output[1:]) if isinstance(output, tuple) else h
        return hook
