"""verdict.sv.hub: token shapes, norm matching, null tokens, injection at placeholder positions, serialisation."""
import numpy as np
import pytest

torch = pytest.importorskip("torch")

from verdict.sv import hub as H  # noqa: E402


def _sign():
    return {"crops": np.random.randn(3, 1280).astype(np.float32), "geo": np.random.rand(15).astype(np.float32),
            "probs": np.array([0.1, 0.0, 0.7, 0.2, 0.0], np.float32)}


def _junc():
    return {"seq": np.random.rand(9, 18).astype(np.float32), "flags": np.array([1.0, 0.0], np.float32)}


@pytest.mark.parametrize("kind", ["encoder", "mlp"])
def test_token_shapes_and_norm(kind):
    hub = H.Hub(hidden=64, emb_norm=1.0, experts=["sign", "junction"], kind=kind)
    with torch.no_grad():
        s = hub.tokens("sign", _sign(), "cpu", torch.float32)
        j = hub.tokens("junction", _junc(), "cpu", torch.float32)
    assert s.shape == (H.n_tokens("sign"), 64) and j.shape == (H.n_tokens("junction"), 64)
    # LayerNorm scaled to the embedding norm, times the gate (0.1 at init)
    assert torch.allclose(j.norm(dim=1), torch.full((2,), 0.1), atol=0.02)


def test_null_mode_returns_learned_null():
    hub = H.Hub(hidden=32, emb_norm=1.0, experts=["junction"])
    assert torch.equal(hub.tokens("junction", _junc(), "cpu", torch.float32, "null"), hub.null["junction"])


def test_injector_replaces_only_placeholder_rows():
    class Tok:
        def convert_tokens_to_ids(self, t):
            return {"<|perc_sign|>": 7, "<|perc_junc|>": 8, "<|perc_traf|>": 9}[t]

    class M(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.e = torch.nn.Embedding(10, 4)

        def get_input_embeddings(self):
            return self.e

    m = M()
    inj = H.Injector(m, Tok())
    ids = torch.tensor([[1, 8, 8, 2]])
    base = m.e(ids)
    inj.pending = {"junction": torch.ones(2, 4) * 5}
    out = m.e(ids)
    assert torch.equal(out[0, 1:3], torch.ones(2, 4) * 5) and torch.equal(out[0, [0, 3]], base[0, [0, 3]])
    inj.pending = None
    assert torch.equal(m.e(ids), base)


def test_serialise_mentions_top_class():
    assert "P.130 0.70" in H.serialise("sign", _sign())
    assert "crosswalk" in H.serialise("junction", _junc())


def test_v3_layer_injection_only_at_placeholders_and_zero_gate_is_identity():
    class Tok:
        def convert_tokens_to_ids(self, t):
            return 8

    class Layer(torch.nn.Module):
        def forward(self, h):
            return (h * 1.0,)

    class LM(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.layers = torch.nn.ModuleList([Layer() for _ in range(3)])

    class M(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.e = torch.nn.Embedding(10, 4)
            self.language_model = LM()

        def get_input_embeddings(self):
            return self.e

        def forward(self, ids):
            h = self.e(ids)
            for l in self.language_model.layers:
                h = l(h)[0]
            return h

    m = M()
    ad = H.JunctionAdapterV3(hidden=4, emb_norm=1.0, layers=(1,))
    inj = H.LayerInjector(m, Tok(), ad, "<|perc_junc|>")
    ids = torch.tensor([[1, 8, 8, 2]])
    base = m(ids).detach()
    toks = torch.ones(2, 4)
    inj.tokens = toks
    with torch.no_grad():
        out0 = m(ids)                                  # layer gate = 0: only the input-embedding write differs
    assert torch.allclose(out0[0, [0, 3]], base[0, [0, 3]])
    assert torch.allclose(out0[0, 1:3], toks * 0.1)
    with torch.no_grad():
        ad.layer_gates["1"].fill_(0.5)
        out1 = m(ids)
    assert torch.allclose(out1[0, 1:3], toks * 0.1 + 0.5 * toks)
    assert torch.allclose(out1[0, [0, 3]], base[0, [0, 3]])
    inj.tokens = None
    assert torch.allclose(m(ids), base)
