"""K0.x: latent token injection into Qwen3.5 (tiny random model, same code path as Qwen3.5-4B)."""
import torch, transformers
from transformers import Qwen3_5ForConditionalGeneration, Qwen3_5Config
torch.manual_seed(0)
cfg = Qwen3_5Config(
    text_config=dict(hidden_size=128, intermediate_size=256, num_hidden_layers=4, num_attention_heads=4, num_key_value_heads=2,
                     head_dim=32, linear_num_key_heads=2, linear_num_value_heads=4, linear_key_head_dim=16, linear_value_head_dim=16,
                     layer_types=["linear_attention"] * 3 + ["full_attention"], vocab_size=248320, tie_word_embeddings=True,
                     rope_parameters={"mrope_interleaved": True, "mrope_section": [2, 1, 1], "rope_type": "default",
                                      "rope_theta": 1e7, "partial_rotary_factor": 0.25}),
    vision_config=dict(depth=2, hidden_size=64, intermediate_size=128, num_heads=2, out_hidden_size=128,
                       patch_size=16, spatial_merge_size=2, temporal_patch_size=2, num_position_embeddings=2304),
    tie_word_embeddings=True)
model = Qwen3_5ForConditionalGeneration(cfg).eval()
emb = model.model.language_model.embed_tokens
print("transformers", transformers.__version__, "| lm_head tied:", model.lm_head.weight.data_ptr() == emb.weight.data_ptr())
IMG, VS, VE = cfg.image_token_id, cfg.vision_start_token_id, cfg.vision_end_token_id
EV, W = 248055, 1234                       # placeholder candidate and an ordinary token
grid = torch.tensor([[1, 4, 4]])           # 16 patches -> 4 merged image tokens
pix = torch.randn(16, 3 * 2 * 16 * 16)
def ids_with(tok):
    return torch.tensor([[11, 22, VS] + [IMG] * 4 + [VE, 33, tok, 44, tok, 55]])
ids_w, ids_ev = ids_with(W), ids_with(EV)
tt = (ids_w == IMG).int()   # mm_token_type_ids: 1 = image token (the processor returns this)
with torch.no_grad():
    ref = model(input_ids=ids_w, pixel_values=pix, image_grid_thw=grid, mm_token_type_ids=tt).logits
    # training path: own embeddings, replace placeholder rows, pass input_ids AND inputs_embeds
    E = emb(ids_ev).clone(); mask = ids_ev == EV
    Z = emb.weight[W].expand(int(mask.sum()), -1)
    E[mask] = Z
    out = model(input_ids=ids_ev, inputs_embeds=E, pixel_values=pix, image_grid_thw=grid, mm_token_type_ids=tt).logits
print("K0.1 identity (inputs_embeds path) max|dlogit| =", (out - ref).abs().max().item())
# K0.3 position ids depend only on input_ids layout (image tokens), not on placeholder values
p1 = model.model.compute_3d_position_ids(input_ids=ids_w, image_grid_thw=grid, video_grid_thw=None, inputs_embeds=emb(ids_w),
                                         attention_mask=None, cache=None, mm_token_type_ids=tt) if hasattr(model.model, "compute_3d_position_ids") else None
p2 = model.model.compute_3d_position_ids(input_ids=ids_ev, image_grid_thw=grid, video_grid_thw=None, inputs_embeds=E,
                                         attention_mask=None, cache=None, mm_token_type_ids=tt) if p1 is not None else None
print("K0.3 position_ids equal:", None if p1 is None else bool(torch.equal(p1, p2)))
# K0.2 generation path: forward hook on embed_tokens
Zbuf = {"Z": Z}
def hook(mod, inp, outp):
    m = inp[0] == EV
    if m.any():
        outp = outp.clone(); outp[m] = Zbuf["Z"].to(outp.dtype)
    return outp
h = emb.register_forward_hook(hook)
with torch.no_grad():
    out_hook = model(input_ids=ids_ev, pixel_values=pix, image_grid_thw=grid, mm_token_type_ids=tt).logits
    g_hook = model.generate(input_ids=ids_ev, pixel_values=pix, image_grid_thw=grid, mm_token_type_ids=tt, max_new_tokens=8, do_sample=False)
h.remove()
with torch.no_grad():
    g_ref = model.generate(input_ids=ids_w, pixel_values=pix, image_grid_thw=grid, mm_token_type_ids=tt, max_new_tokens=8, do_sample=False)
print("K0.2 hook path vs reference max|dlogit| =", (out_hook - ref).abs().max().item())
print("K0.2 greedy generation identical:", torch.equal(g_hook[0, ids_ev.shape[1]:], g_ref[0, ids_w.shape[1]:]))
# gradient reaches Z through the frozen model
for p in model.parameters(): p.requires_grad_(False)
Zg = torch.randn(int(mask.sum()), 128, requires_grad=True)
E2 = emb(ids_ev).detach().clone(); E2[mask] = Zg
loss = model(input_ids=ids_ev, inputs_embeds=E2, pixel_values=pix, image_grid_thw=grid, mm_token_type_ids=tt).logits[0, -1].logsumexp(-1)
loss.backward()
print("K11.2 grad on Z nonzero:", bool(Zg.grad.abs().sum() > 0), "| any model param grad:", any(p.grad is not None for p in model.parameters()))
# RMS of embedding rows (rho) for the real model is measured the same way:
print("rho(tiny random) =", emb.weight.pow(2).mean(-1).sqrt().median().item())
