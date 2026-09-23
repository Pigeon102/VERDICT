"""
E1 detector bake-off: train RF-DETR-M on the VN traffic-sign dataset.
Run via: python scripts/patched_run.py scripts/train_rfdetr.py
"""
import functools

from rfdetr import RFDETRMedium

ROOT = "/home/jovyan/work/traffic-sign-dath"

# torch 2.4 (this container's build) enforces weights_only=True by default;
# rfdetr's own official pretrain checkpoint (MD5-verified download from
# Roboflow) contains a few plain Python objects (argparse.Namespace etc.)
# that need the full loader. This is the library's official release
# checkpoint, not a third-party file, so trusting it is appropriate (this is
# exactly what the library's own error message recommends for legitimate
# use). `trust_checkpoint=True` on the constructor only covers the initial
# model build though -- `.train()` builds a *second*, separate
# RFDETRModelModule (the pytorch_lightning wrapper) that reloads the same
# checkpoint via its own `load_pretrain_weights(self.model, self.model_config)`
# call with no way to pass `trust` through, always defaulting to False (an
# upstream gap, not something our own config controls). Patch that module's
# bound reference to default trust=True to match.
import rfdetr.training.module_model as _rfdetr_module_model
_rfdetr_module_model.load_pretrain_weights = functools.partial(
    _rfdetr_module_model.load_pretrain_weights, trust=True
)

model = RFDETRMedium(
    trust_checkpoint=True,
)
model.train(
    dataset_dir=f"{ROOT}/data/vn_bbox_star092304/rfdetr_coco",
    output_dir=f"{ROOT}/results/E1_detector_bakeoff/rfdetr_m",
    epochs=100,
    # MIG slice has 20GB VRAM; YOLO26-M only used ~9.35GB at batch=16, so
    # there's headroom. Same effective batch (16) as before, but as one real
    # batch instead of 2 accumulated steps of 8 -> fewer optimizer steps,
    # faster wall-clock. Back off to batch_size=8/grad_accum_steps=2 if this OOMs.
    batch_size=16,
    grad_accum_steps=1,
    lr=1e-4,
    early_stopping=True,
    early_stopping_patience=7,
    early_stopping_min_delta=0.001,
)
print("RF-DETR-M training finished.")
