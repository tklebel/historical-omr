"""MuSViT (PRAIG, ECCV 2026; data/external/musvit) as the SMT encoder, in place of the 2M-parameter ConvNeXt trained from scratch.

MuSViT is a ViT-B/16 trained as a masked autoencoder, without labels, on 9.7M IMSLP page images at 1024x1024, pixels in [0, 1]
(its README: T.ToTensor(), no mean/std normalisation; our pictures are grey in [0, 1] with white = 1, so no extra scaling).
This wrapper:
- loads the ViT with mask_ratio 0 and passes noise = arange, so no patch is dropped and the patches keep their picture order
  (ViTMAE shuffles by argsort(noise); the README of the weights says the same);
- turns the 3-channel patch embedding into a 1-channel one by summing the RGB kernels: for a grey picture repeated to RGB the
  result is bit-for-bit the same conv, and the input is not copied three times;
- interpolates the fixed sin-cos position table (64x64 for pages) to our grid (16 rows x W/16 columns) with the stock
  `interpolate_pos_encoding=True` (bicubic, as the ViT code does);
- drops the CLS token, projects 768 -> d_model with one linear layer, and returns (B, d_model, H/16, W/16): the same shape and
  layout the ConvNeXt `last_hidden_state` has, so SMTModelForCausalLM.forward_decoder (pos2D, then flatten rows x columns) and
  train/fast_decode.greedy run unchanged. Patch 16 == the stock encoder's 16x reduction, so pos2D's table (maxh/16, maxw/16) fits.
Right padding: a batch pads pictures on the right with white (train_smt.batch); the stock path encodes the white as content and the
decoder has no memory mask (modeling_smt.py: memory_key_padding_mask=None). This does the same: white padding patches are encoded
and offered to cross-attention. One difference the reader should know: ViT attention is global, so padding patches also feed into the
real patches of the same picture, where ConvNeXt only mixes within its receptive field.

Width that is not a multiple of 16: the patch conv (stride 16) floors, exactly as ConvNeXt (stride 4, then 2, 2) floors to W//16.
"""
from pathlib import Path
from types import SimpleNamespace

import torch
import torch.nn as nn
from transformers import ViTMAEConfig, ViTMAEModel

ROOT = Path(__file__).resolve().parent.parent
WEIGHTS = ROOT / "data" / "external" / "musvit"   # config.json + model.safetensors (PRAIG/musvit, 85M encoder; relative to the repo so a symlink serves on Linz)


class MuSViTEncoder(nn.Module):
    def __init__(self, d_model: int = 256, weights: Path = WEIGHTS, pretrained: bool = True, grad_checkpoint: bool = False):
        """pretrained=False builds the same architecture with random weights (decode rebuilds the model and then loads last.pt, so the 467 MB
        weight file is only needed where a run starts)."""
        super().__init__()
        cfg = ViTMAEConfig.from_pretrained(weights)
        cfg.mask_ratio = 0.0
        cfg._attn_implementation = "sdpa"
        self.vit = ViTMAEModel.from_pretrained(weights, config=cfg) if pretrained else ViTMAEModel(cfg)
        rgb = self.vit.embeddings.patch_embeddings.projection
        grey = nn.Conv2d(1, rgb.out_channels, rgb.kernel_size, rgb.stride)
        grey.weight.data.copy_(rgb.weight.data.sum(1, keepdim=True))
        grey.bias.data.copy_(rgb.bias.data)
        self.vit.embeddings.patch_embeddings.projection = grey
        self.vit.embeddings.patch_embeddings.num_channels = 1
        self.vit.config.num_channels = 1
        if grad_checkpoint:
            self.vit.gradient_checkpointing_enable()
        self.patch = cfg.patch_size
        self.proj = nn.Linear(cfg.hidden_size, d_model)

    def forward(self, pixel_values: torch.Tensor):
        """(B, 1, H, W) grey in [0, 1] -> .last_hidden_state (B, d_model, H // patch, W // patch)."""
        b, _, h, w = pixel_values.shape
        gh, gw = h // self.patch, w // self.patch
        noise = torch.arange(gh * gw, device=pixel_values.device, dtype=torch.float32).expand(b, -1)   # argsort(noise) is the identity: no shuffle
        hidden = self.vit(pixel_values=pixel_values, noise=noise, interpolate_pos_encoding=True).last_hidden_state[:, 1:]   # drop CLS
        feats = self.proj(hidden).view(b, gh, gw, -1).permute(0, 3, 1, 2)
        return SimpleNamespace(last_hidden_state=feats)


def swap_in_musvit(model, pretrained: bool = True, grad_checkpoint: bool = False):
    """Replace the ConvNeXt of an SMTModelForCausalLM (train_smt.model_for) with MuSViT. The decoder, pos2D and the 16x reduction stay."""
    assert model.width_reduction == model.height_reduction == 16, (model.width_reduction, model.height_reduction)
    model.encoder = MuSViTEncoder(d_model=model.config.d_model, pretrained=pretrained, grad_checkpoint=grad_checkpoint)
    assert model.encoder.patch == 16, model.encoder.patch
    return model
