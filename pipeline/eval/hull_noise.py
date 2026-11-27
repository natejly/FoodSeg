"""Spatially correlated depth noise for the MF3D simulator (the stock renderer's noise is iid per pixel; real iPad noise has lag-1
autocorrelation ~0.97, results/error_budget/parts/floor.md s.5). `install(corr_frac, pix)` patches mf3d_to_scan.Renderer.depth:
noise = sigma (sqrt(1 - corr_frac) white + sqrt(corr_frac) gaussian-filtered white, unit variance each), total std sigma."""
from __future__ import annotations

import numpy as np


def install(corr_frac: float = 0.8, pix: float = 3.0) -> None:
    from scipy.ndimage import gaussian_filter

    from eval import mf3d_to_scan as M

    def depth(self, R, eye, sigma):
        t, tp, food, _, d = self.cast(R, eye, self.Kd, M.DW, M.DH)
        z = np.where(food, t, tp)
        ok = np.isfinite(z) & (z > 0.05)
        w = self.rng.normal(0, 1, (M.DH, M.DW))
        s = gaussian_filter(self.rng.normal(0, 1, (M.DH, M.DW)), pix)
        s /= s.std()
        z = z + (sigma * (np.sqrt(1 - corr_frac) * w + np.sqrt(corr_frac) * s)).ravel()
        z[~ok] = 0.0
        return z.reshape(M.DH, M.DW).astype(np.float32), ok.reshape(M.DH, M.DW)

    M.Renderer.depth = depth
