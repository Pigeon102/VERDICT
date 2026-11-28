# Latent channel v3: what to send in latent form, how to inject it, how to train it

29/11/2026. This builds on `LATENT_HUB_RESEARCH.md` (v2) and `src/verdict/sv/hub.py`. **[S]** means a cited source says it. **[I]** means our inference. Sources from the v2 note are not repeated here.

## 0. Three findings from our own code and logs (read these first)

1. **The text control does not carry the same information as the latent channel.** [I, from `hub.py: serialise`] For the junction expert, `serialise()` writes only the **middle frame** of the 9×18 sequence. For traffic it writes only the **number** of tracks. The latent channel gets all 9 frames and every track. So the comparison "latent vs text_serial" so far mixes up two things: the channel and the amount of information. A fair v3 comparison needs an **information-matched** text version: all 9 frames as a compact table, and a traffic summary.
2. **The sign form is already solved by text.** [I, from LOG] "Governs my road" balanced accuracy (BA) is 1.00 on val with the text channel, so on val no channel can show a gain there. The only form where the channels can differ is the junction form (BA about 0.74–0.76).
3. **Zone IoU is too indirect to compare channels.** [I] It sits downstream of thresholding and ASP. Two runs of the same configuration already differ by 0.03 (0.542 vs 0.576). Compare channels with **per-candidate junction metrics** instead (NLL, AUROC, BA at a val-chosen threshold), using a paired bootstrap over candidates and pooling ≥3 seeds. Keep Zone IoU as a secondary, end-to-end metric.

## 1. Which information needs a latent channel, per expert

Rule [I]: send a quantity in latent form only if (a) text loses or distorts it, **and** (b) it can affect the answer. Test (a) with probes and test (b) with a classifier on the features alone.

Evidence that text distorts numbers:
- LLM tokenisation of numbers is discrete and discontinuous, which hurts numerically dense data [S] https://arxiv.org/abs/2310.02989
- On a time-series exam, plots beat text tokenisation of the same series [S] https://arxiv.org/pdf/2410.14752
- Text versions of series are very long in tokens [S] https://arxiv.org/pdf/2411.06018
- Against that, text perception is very data-efficient: Agent-Driver, about 230 samples (v2 note). LLMs also hold linear internal representations of continuous quantities such as space and time [S] https://arxiv.org/abs/2310.02207, so short, rounded numbers are probably recoverable from text [I].

| Expert / quantity | Lost in text? | Decision |
|---|---|---|
| Sign class probs (5) | No. Top-3 at 2 decimals keeps almost all of it; entropy can be written out | **Text** |
| Sign geometry (15 numbers over time) | Partly. The trajectory *shape* (lateral drift vs size growth, side of road) is a relation between numbers that the LLM has to compute itself | **Text, with derived features written out** (side, drift slope, growth rate). The form is saturated, so do not use latent here |
| Sign crop embedding (1280-d) | Yes, it has no text equivalent. But it is mostly class identity, which the probs already give | **Drop**, unless a classifier on the features shows it predicts "governs" beyond probs + geometry |
| Junction seg stats, 9 frames × 18 | Yes, the **temporal pattern** (road reaching the edge rises then falls as the car passes; where the peak is relative to the candidate frame). 162 numbers is a long table for a 4B model | **Latent candidate #1.** Also give an information-matched text table as the control |
| Junction coarse spatial map (optional, e.g. an 8×14 class grid per frame) | Yes. Spatial layout cannot be written as short text | **Latent candidate #2.** Only if the 162 stats leave a gap to the probe ceiling |
| Plate type probs + OCR draft + confidence | No. A short string plus "conf 0.62, low at char 4" | **Text** |
| Traffic tracks (set, variable size, occlusion) | Yes, for set structure and positions over time. But it matters to these two forms only through occlusion | **Text summary first** (counts by class, "large vehicle covered the sign area for x s"). Latent set encoder is low priority |

**How to test "lost in text"** [I]. Pick derived targets q: frame index of the peak edge-road value, rise/fall slope, sign drift sign, prob entropy. Then:
- (i) **Ceiling.** Ridge or logistic regression on the raw features.
- (ii) **Text.** A linear probe on frozen hidden states at layers {7, 15, 23, 31} with the serialised text in context.
- (iii) **Latent.** The same probe with the latent tokens instead.

If (ii) ≈ (i), text is enough for q. A gap (i) − (ii) shows what text loses; (iii) shows how much of that latent recovers. Also fit a **classifier on the features alone** for the junction label. If it is no better than the text-LoRA VLM, no channel can add much (cf. https://arxiv.org/abs/2406.16964 in v2).

## 2. Adapters: separate and tiny, not a shared hub

Evidence:
- The connector type matters little; the number of tokens and the input quality matter more (MM1, v2 note).
- A resampler loses locality (Honeybee).
- TOKEN and OmniDrive use one MLP per token type (v2 note).
- xRAG's bridge into a frozen LLM is just a 2-layer MLP [S] https://arxiv.org/html/2405.13792

With about 224 forms, the v2 encoder (2 transformer layers + pooler, about 1.5–3M parameters per expert) is over-parameterised [I]. The experts are heterogeneous, so a shared hub has nothing to share [I].

Recommendation [I]:
- **Junction:** flatten 9×18 (+ 2 flags), then MLP 164→256→K·256, K = 2. Alternative: Conv1d(18→64, k=3)×2 over time, then 2 tokens. With 9 steps a temporal transformer gains nothing. Add a temporal-offset input (candidate frame index) so the "is it at this moment" relation is explicit.
- **Spatial map (if used):** a few conv layers, then 4 tokens on a 2×2 grid, which keeps locality as Honeybee advises.
- **Traffic (if used):** DeepSets (shared per-track MLP, then mean+max pool), giving 1–2 tokens.
- **Output:** Linear(256→2560), LayerNorm, norm matching, gate. Keep the v2 output path.
- **Separate adapters:** each expert's adapter, null token and gate stay separate, so per-expert ablation is clean.

## 3. Injection beyond input soft tokens

Facts about Qwen3.5-4B [S, config] https://huggingface.co/Qwen/Qwen3.5-4B/raw/main/config.json:
- 32 layers, hidden size 2560.
- `full_attention_interval: 4`: layers 3, 7, …, 31 are full (gated) attention and the other 24 are Gated DeltaNet linear attention.
- `deepstack_visual_indexes: []`.

Gated DeltaNet keeps a gated, delta-rule-updated memory and is weaker at retrieval than attention [S] https://arxiv.org/abs/2412.06464; the family uses a 3:1 hybrid [S] https://huggingface.co/blog/mlabonne/qwen35. Consequence [I]: only 8 layers can attend to a soft token directly. In the other 24 layers it is mixed into a recurrent state. So **put perception tokens right before the question**, and prefer methods that write into the full-attention layers.

| Method | Evidence | Params (our size) | Data need | On the hybrid Qwen3.5 |
|---|---|---|---|---|
| Input soft tokens (v2) | LLaVA/TOKEN; v2 note | about 0.7–1M per expert | low–medium | Works; tokens must survive 24 recurrent layers [I] |
| **Multi-layer residual injection (DeepStack-like)**: add a gated projection of the expert vector to the hidden state at the placeholder positions at layers {3, 11, 19} | DeepStack: +2.7/+2.9 points avg over 9 benchmarks [S] https://arxiv.org/abs/2406.04334; LLaMA-Adapter V2 feeds visual tokens only to early layers [S] https://arxiv.org/abs/2304.15010 | +0.7M per layer | low | A forward hook on decoder layers; layer-agnostic. Qwen3.5 has no DeepStack pretraining (empty index list), so **zero-init gates** are required [I] |
| **Zero-init gated attention to perception keys in full-attention layers** (LLaMA-Adapter style) | 1.2M params, 52K samples, gating initialised to zero to preserve the base model [S] https://arxiv.org/abs/2303.16199 | about 0.5M per layer × 4 (layers 19–31) | low–medium | Natural for the 8 attention layers; skip the DeltaNet layers [I] |
| Flamingo gated cross-attention blocks | Flamingo: tanh gate needed (v2 note), but trained on billions of tokens | about 1.4M per block with a 256-d bottleneck × 8 = 11M | high | Insert only before the 8 attention layers; risky at 224 forms [I] |
| Prefix / deep prompt tuning | Prefix tuning: 0.1% params, beats fine-tuning in low-data settings [S] https://arxiv.org/abs/2101.00190; P-tuning v2: deep prompts, 0.1–3% params [S] https://arxiv.org/abs/2110.07602 | small | low | Prefixes are **task-level** (not per sample) unless they are generated from features. For DeltaNet layers a "prefix" means an initial recurrent state; standard PEFT prefix/KV caching may not support the hybrid cache [I]. Equivalent to the row above |
| KV-cache injection | the same as prefix at attention layers [I] | — | — | Only the 8 attention layers; no advantage over gated attention [I] |
| Middle-layer-only tokens | Visual information flows into question tokens in shallow layers (whole image) and middle layers (objects), then moves to the answer position in deep layers [S] https://arxiv.org/abs/2411.18620; image tokens get little attention in deep layers [S] https://arxiv.org/abs/2403.06764 | — | — | Choose injection layers in 7–19 [I] |
| Activation steering (ActAdd) | Training-free, one fixed direction from a pair of contrasting prompts [S] https://arxiv.org/abs/2308.10248 | 0 | none | Cannot carry per-sample continuous information. Use only as a **diagnostic**: does the latent move the "intersection vs none" direction? A learned per-sample steer at the answer position is essentially **late fusion** [I] |

Add a **late-fusion control** [I]: logit(text-LoRA VLM) + w·logit(classifier on the features alone), with w fit on val. If the latent channel cannot beat this, its benefit is not "communication".

## 4. Training so that the channel is used

- **Self-distillation from the text channel.** xRAG trains with NLL + α·KL from a teacher that sees the full text context. Removing it dropped the Mistral-7B average from 44.58 to 41.49 and lowered resilience [S] https://arxiv.org/html/2405.13792. Here [I]:
  - Teacher = LoRA model with the **information-matched** text.
  - Student = latent channel, trained with NLL + α·KL on the answer distribution (α = 1–2, T = 1), plus an optional MSE on the answer-position hidden state at layer 15.
  - Anneal α towards 0 so the student can exceed the teacher.
- **Reconstruction / contrastive alignment (stage 1).** xRAG stage 1 trains "[X] … paraphrased as: [D]" so the soft token can reconstruct its text [S, same]. We already have feature-caption QA. Add InfoNCE between pooled adapter tokens and the frozen LLM's mean hidden state of the serialised text. Run perception on **all** junction candidates, labelled or not. TOKEN found pre-alignment negligible (v2 note), so treat this as a test, not a given.
- **Modality dropout / bottleneck.** ModDrop drops whole channels so that each one is learned and missing channels are tolerated [S] https://arxiv.org/abs/1501.00102. MLLMs tend to use text shortcuts and under-use other inputs [S] https://arxiv.org/pdf/2508.10552, https://arxiv.org/abs/2505.18657. Apply three dropouts [I]:
  - **image dropout** p = 0.3 (blurred or low-res frames), so the frames are not a shortcut;
  - **text-perception dropout** in the latent+text variant;
  - the existing expert dropout of 0.25.
- **Auxiliary losses** [I]:
  - (a) A **deep-supervision head** on the adapter output that predicts the label. The adapter then learns the task even if the LLM ignores it, and this gives the feature-only classifier for free.
  - (b) A **probing loss**: a linear head at layer 15, placeholder positions, regressing 4–6 raw targets (peak frame, edge values at the candidate frame), weight 0.1.
- **Curriculum** [I]: stage 1 alignment (LLM frozen), then stage 2 with LoRA + adapter, adapter lr 2e-4; unfreeze image dropout only after epoch 1.
- **Detecting "ignored".** Track three signals per run [I]:
  - gate values;
  - attention mass on perception tokens in the 8 attention layers;
  - **flip rate** under shuffle: the fraction of predictions that change when features are swapped. Near 0 means the channel is ignored.

## 5. Experimental plan (2×RTX 5090, 1–2 days)

Primary metric: junction NLL and AUROC per candidate, with a paired bootstrap over candidates (pooled seeds). Secondary: BA at a val-chosen threshold, Zone IoU. Each cell has 3 seeds and runs on both GPUs in parallel. Inference-time controls cost no training: **null**, **shuffle**, and **swap between items**.

| Phase | Runs | Purpose | Est. |
|---|---|---|---|
| P0 (CPU, 2 h) | Information-matched `serialise` (9-frame table, sign derived features, traffic summary); classifier on the features alone (LR/GBM, CV); probe targets | Fix the control; find the ceiling | 0 GPU |
| P1 | T0 (no perception), **T1 (matched text)**, L1 (junction latent-MLP, other experts as text), L1+T1; + late fusion (no training) | Answer the channel question, information held equal | 12 runs |
| P2 | Best of L1/L1+T1 × {input tokens, residual injection at layers 3/11/19, zero-init gated attention at layers 19–31} | Injection site | 6 new runs |
| P3 | Best of P2 + {KL distillation, image dropout, aux probe+deep-supervision}, then all combined | Training methods | 12 runs |
| P4 | Probe battery (text vs latent vs ceiling); per-expert ablation (null for one expert at a time); spatial-map latent only if P0 shows a gap | Mechanism | inference + 3 runs |
| P5 | Best latent vs T1: add seeds 3–4; **test once** | Final claim | 4 runs |

Wall time depends on run length. With the current hub runs at roughly 30–45 minutes each [I; check LOG], P1–P3 take about one day on two GPUs.

**Success criteria** (all required):
1. The latent channel (or latent + text) beats **T1** on junction NLL, with the 95% paired-bootstrap CI excluding 0, and the AUROC gain is larger than the between-seed std.
2. Under shuffle the result falls to T0 level and the flip rate is high; null ≈ T0.
3. It beats **late fusion**.
4. In the probes, latent recovers targets that text does not.

If the gain disappears once the text is information-matched, report that **text is sufficient** at this data scale. Per v2 §5 that is a valid result and it is consistent with Agent-Driver.

**Recommended default** [I]:
- Text for sign, plate and the traffic summary.
- A tiny MLP latent for the junction temporal pattern, injected as input tokens **plus** zero-init residual injection at layers 11/19.
- Trained with KL distillation from the matched-text teacher, image dropout and deep supervision.
