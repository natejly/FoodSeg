"""CPU smoke test for the Phase 1 sweep: every arch builds (no weights, no data) with the rgbd_thick
input (3 + 3 channels, 336x448), forwards to 5 outputs, and ViTs get sane LLRD groups.

    python -m eval.test_n5k_models [arch ...]      # default: all Phase 1 archs
"""
import sys

import torch

from eval.n5k_train import EXTRA, TARGETS, build_model, llrd_groups

ARCHS = ["convnext_base.fb_in22k_ft_in1k", "convnext_large.fb_in22k_ft_in1k", "convnext_xlarge.fb_in22k_ft_in1k",
         "vit_large_patch16_dinov3.lvd1689m", "vit_large_patch16_siglip_384.v2_webli"]


def check(arch: str) -> None:
    m = build_model(arch, EXTRA["rgbd_thick"], 0.1, (336, 448), pretrained=False).eval()
    with torch.no_grad():
        out = m(torch.randn(1, 6, 336, 448))
    assert out.shape == (1, len(TARGETS)), out.shape
    n = sum(p.numel() for p in m.parameters())
    msg = ""
    if "vit" in arch:
        g = llrd_groups(m, 5e-5, 5e-4, 0.05, 0.8)
        assert sum(len(x["params"]) for x in g) == len(list(m.parameters())), "param lost/duplicated"
        lrs = sorted({x["lr"] for x in g})
        assert lrs[0] < 1e-6 and lrs[-1] == 5e-4, lrs
        msg = f"  llrd groups {len(g)}, lr {lrs[0]:.1e}..{lrs[-1]:.1e}"
    print(f"OK {arch}  {n / 1e6:.1f}M params{msg}", flush=True)


if __name__ == "__main__":
    for a in sys.argv[1:] or ARCHS:
        check(a)
