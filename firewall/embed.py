"""G6 image embedding key: ImageNet resnet18, global-pooled 512-d features, L2-normalised, CPU only.
Catches page near-duplicates the perceptual hash misses (heavier re-crop, scaling). Threshold: see EMB_THRESHOLD."""
import os

import torch
import torchvision

# weights are cached here (downloaded once from download.pytorch.org)
os.environ.setdefault("TORCH_HOME", "/data/nfs/ruggsea/historical-omr/data/torch-cache")
EMB_THRESHOLD = 0.98  # measured: no gap. 406 different-work pairs 0.700-0.977; mild copies 0.973-0.997; heavy 0.874-0.985
# NOT USED ON REAL SCANS (2026-10-13): 8 real same-scan pairs (MusiCorpus OmniOMR test page vs our MZK download) score
# 0.969-0.984, while unrelated pool pages reach 0.985 against eval pages (top 3 looked at: different music).
# Measured with firewall/embed_check.py; DECISIONS 2026-10-13.
_model = None
torch.set_num_threads(min(8, os.cpu_count()))  # default is every core (384 here), which is slower for one small net


def _net():
    global _model
    if _model is None:
        m = torchvision.models.resnet18(weights="IMAGENET1K_V1")
        m.fc = torch.nn.Identity()
        _model = m.eval()
    return _model


def embed(img, size: int = 384) -> list[float]:
    """Whole page squeezed to size x size (aspect ratio does not matter for a near-duplicate test)."""
    g = img.convert("RGB").resize((size, size))
    t = torchvision.transforms.functional.to_tensor(g)
    t = torchvision.transforms.functional.normalize(t, [0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    with torch.no_grad():
        v = _net()(t[None])[0]
    return (v / v.norm()).tolist()
