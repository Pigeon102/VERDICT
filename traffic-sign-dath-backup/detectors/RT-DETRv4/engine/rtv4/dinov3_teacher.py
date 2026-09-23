"""
RT-DETRv4: Painlessly Furthering Real-Time Object Detection with Vision Foundation Models
Copyright (c) 2025 The RT-DETRv4 Authors. All Rights Reserved.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from ..core import register
import logging
from torchvision.transforms import v2 as transforms

_logger = logging.getLogger(__name__)


@register()
class DINOv3TeacherModel(nn.Module):
    def __init__(self,
                 dinov3_repo_path: str,
                 dinov3_weights_path: str,
                 dinov3_model_type: str = "dinov3_vitb16",
                 patch_size: int = 16,
                 mean=(0.485, 0.456, 0.406),
                 std=(0.229, 0.224, 0.225)):
        super().__init__()
        self.dinov3_repo_path = dinov3_repo_path
        self.dinov3_weights_path = dinov3_weights_path
        self.patch_size = patch_size

        _logger.info(f"[Teacher Model] Attempting to load DINOv3 teacher via torch.hub.load...")
        _logger.info(f"[Teacher Model] DINOv3 repo path: {dinov3_repo_path}")
        _logger.info(f"[Teacher Model] DINOv3 weights path: {dinov3_weights_path}")

        try:
            self.model = torch.hub.load(
                dinov3_repo_path,
                dinov3_model_type,
                source='local',
                weights=dinov3_weights_path
            )
            self.model.eval()
            for param in self.model.parameters():
                param.requires_grad = False

            _logger.info(f"[Teacher Model] Successfully loaded DINOv3 teacher from local repo and weights.")
            self.teacher_feature_dim = self.model.embed_dim

        except Exception as e:
            _logger.error(f"[Teacher Model] Failed to load DINOv3: {e}")
            raise

        self.normalize_transform = transforms.Normalize(mean=mean, std=std)
        self.avgpool_2x2 = nn.AvgPool2d(kernel_size=2, stride=2)

        _logger.info(f"[Teacher Model] DINOv3 initialized. Feature dimension: {self.teacher_feature_dim}.")
        _logger.info(
            f"[Teacher Model] Teacher model is configured to output features at a resolution that is 2x2 of the student's highest-level features after 2x downsampling.")

    def forward(self, images: torch.Tensor):
        processed_images = self.avgpool_2x2(self.normalize_transform(images))

        with torch.no_grad():
            dinov3_output_dict = self.model(processed_images, is_training=True, masks=None)
            patch_tokens = dinov3_output_dict["x_norm_patchtokens"]

            if patch_tokens.dim() != 3:
                _logger.error(
                    f"[Teacher Model] Expected 3D patch tokens, but got {patch_tokens.dim()}D tensor. Shape: {patch_tokens.shape}")
                raise ValueError("DINOv3 model's output 'x_norm_patchtokens' is not in expected 3D format.")

            B, N_patches, C_teacher = patch_tokens.shape

            H_patches_out = W_patches_out = int(N_patches ** 0.5)
            if H_patches_out * W_patches_out != N_patches:
                _logger.error(
                    f"[Teacher Model] Number of patches {N_patches} is not a perfect square for spatial reshape. Input image size: {images.shape[2:]}. Patch size: {self.patch_size}.")
                raise ValueError(
                    f"Number of patches {N_patches} is not a perfect square, cannot reshape to HxW. Check DINOv3 model output or input image size vs patch_size.")

            teacher_feature_map = patch_tokens.permute(0, 2, 1).reshape(B, C_teacher, H_patches_out, W_patches_out)

            _logger.info(
                f"[Teacher Model] Spatial size: {teacher_feature_map.shape[2:]}")

            return teacher_feature_map.detach()


@register()
class DINOv3HFTeacherModel(nn.Module):
    """
    Adapter that loads DINOv3 via the HuggingFace 'transformers' library
    (facebook/dinov3-*-pretrain-* checkpoints) instead of torch.hub + a local
    facebookresearch/dinov3 checkout + a raw .pth (which requires accepting
    Meta's license on ai.meta.com and is not scriptable). Produces the same
    (B, C, H, W) patch-token feature map as DINOv3TeacherModel.forward().
    """

    def __init__(self,
                 hf_repo_id: str = "facebook/dinov3-vitb16-pretrain-lvd1689m",
                 patch_size: int = 16,
                 mean=(0.485, 0.456, 0.406),
                 std=(0.229, 0.224, 0.225)):
        super().__init__()
        from transformers import DINOv3ViTModel

        self.patch_size = patch_size
        _logger.info(f"[Teacher Model] Loading DINOv3 teacher from HF hub: {hf_repo_id}")
        self.model = DINOv3ViTModel.from_pretrained(hf_repo_id)
        self.model.eval()
        for param in self.model.parameters():
            param.requires_grad = False

        cfg = self.model.config
        self.num_prefix_tokens = 1 + getattr(cfg, "num_register_tokens", 0)  # [CLS] + register tokens
        self.teacher_feature_dim = cfg.hidden_size

        self.normalize_transform = transforms.Normalize(mean=mean, std=std)
        self.avgpool_2x2 = nn.AvgPool2d(kernel_size=2, stride=2)

        _logger.info(
            f"[Teacher Model] DINOv3 (HF) initialized. Feature dimension: {self.teacher_feature_dim}. "
            f"Prefix tokens stripped: {self.num_prefix_tokens}."
        )

    def forward(self, images: torch.Tensor):
        processed_images = self.avgpool_2x2(self.normalize_transform(images))

        with torch.no_grad():
            out = self.model(processed_images)
            patch_tokens = out.last_hidden_state[:, self.num_prefix_tokens:, :]

            B, N_patches, C_teacher = patch_tokens.shape
            H_patches_out = W_patches_out = int(N_patches ** 0.5)
            if H_patches_out * W_patches_out != N_patches:
                raise ValueError(
                    f"Number of patches {N_patches} is not a perfect square, cannot reshape to HxW. "
                    f"Input image size: {images.shape[2:]}, patch_size: {self.patch_size}."
                )

            teacher_feature_map = patch_tokens.permute(0, 2, 1).reshape(B, C_teacher, H_patches_out, W_patches_out)
            return teacher_feature_map.detach()
