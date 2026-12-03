"""AI upscaling with Real-ESRGAN compact models (CPU friendly).

Used by render.py: frames that would otherwise be blown up from low-res
sources are upscaled 4x by the network first, then resized to the output.
"""
import os
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

MODELS = {
    # name: (file, num_conv)
    "anime": ("realesr-animevideov3.pth", 16),   # clean lines, best for game/cartoon footage
    "general": ("realesr-general-x4v3.pth", 32),  # more natural, keeps texture
}
_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


class SRVGGNetCompact(nn.Module):
    def __init__(self, num_in_ch=3, num_out_ch=3, num_feat=64, num_conv=16, upscale=4):
        super().__init__()
        self.upscale = upscale
        body = [nn.Conv2d(num_in_ch, num_feat, 3, 1, 1), nn.PReLU(num_parameters=num_feat)]
        for _ in range(num_conv):
            body += [nn.Conv2d(num_feat, num_feat, 3, 1, 1), nn.PReLU(num_parameters=num_feat)]
        body += [nn.Conv2d(num_feat, num_out_ch * upscale * upscale, 3, 1, 1)]
        self.body = nn.ModuleList(body)
        self.upsampler = nn.PixelShuffle(upscale)

    def forward(self, x):
        out = x
        for m in self.body:
            out = m(out)
        out = self.upsampler(out)
        return out + F.interpolate(x, scale_factor=self.upscale, mode="nearest")


_cache = {}


def load(name="anime"):
    if name not in _cache:
        fn, nc = MODELS[name]
        net = SRVGGNetCompact(num_conv=nc)
        sd = torch.load(os.path.join(_ROOT, fn), map_location="cpu")
        sd = sd.get("params_ema", sd.get("params", sd))
        net.load_state_dict(sd, strict=True)
        net.eval()
        torch.set_num_threads(os.cpu_count() or 4)
        _cache[name] = net
    return _cache[name]


@torch.inference_mode()
def upscale4(frames, name="anime", batch=4):
    """frames: uint8 array (N, h, w, 3) RGB -> uint8 (N, 4h, 4w, 3)."""
    net = load(name)
    out = []
    for i in range(0, len(frames), batch):
        x = torch.from_numpy(np.ascontiguousarray(frames[i:i + batch])).permute(0, 3, 1, 2).float() / 255
        y = net(x).clamp(0, 1)
        out.append((y.permute(0, 2, 3, 1).numpy() * 255 + 0.5).astype(np.uint8))
    return np.concatenate(out)
