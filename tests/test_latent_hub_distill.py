"""latent_hub.target_logits: manual answer-span CE equals the HF shifted labels= CE; row t predicts answer token t."""
import os
import sys

import pytest

torch = pytest.importorskip("torch")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "experiments", "verdict"))
import latent_hub as LH  # noqa: E402


class Toy(torch.nn.Module):
    def __init__(self, V=11, D=8):
        super().__init__()
        self.e, self.h = torch.nn.Embedding(V, D), torch.nn.Linear(D, V)

    def forward(self, input_ids, logits_to_keep=0):
        x = torch.cumsum(self.e(input_ids), 1)                       # causal-ish mixing
        x = x[:, -logits_to_keep:] if logits_to_keep else x
        return type("O", (), {"logits": self.h(x)})()


def test_target_logits_matches_shifted_ce():
    torch.manual_seed(0)
    m = Toy()
    ids = torch.randint(0, 11, (1, 9))
    labels = ids.clone(); labels[:, :5] = -100
    loss, lg = LH.target_logits(m, {"input_ids": ids}, labels)
    full = m(ids).logits
    ref = torch.nn.functional.cross_entropy(full[0, :-1], labels[0, 1:], ignore_index=-100)
    assert torch.allclose(loss, ref, atol=1e-6)
    assert lg.shape == (4, 11) and torch.allclose(lg, full[0, 4:8])
