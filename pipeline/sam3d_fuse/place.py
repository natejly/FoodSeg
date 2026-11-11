"""SAM 3D pm output of one view -> a mesh in the scan world (init placement for `register`), plus the per-view bookkeeping."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import trimesh

from .sdf import MeshSDF, voxel_volume  # noqa: F401  (also sets up the sam3d_real sys.path)
from common import Frame  # noqa: E402


def clean_mesh(verts, faces) -> trimesh.Trimesh:
    m = trimesh.Trimesh(np.asarray(verts, float), np.asarray(faces), process=True)
    m.merge_vertices()
    m.remove_unreferenced_vertices()
    return m


def ext_scale(Qw: np.ndarray, P: np.ndarray, n: np.ndarray, d: float) -> float:
    """The shipped extent-matching scale (eval.sam3d_real.improve.baseline.baseline_row): sqrt(height ratio x long-axis ratio)."""
    hP = float(np.percentile(P @ n + d, 99))
    u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0])
    u2 /= np.linalg.norm(u2)
    v2 = np.cross(n, u2)
    xy = np.stack([P @ u2, P @ v2], 1)
    ax = np.linalg.svd(xy - xy.mean(0), full_matrices=False)[2][0]
    LP = float(np.ptp(np.percentile(xy @ ax, [2, 98])) / 0.96)
    hM = float(np.ptp(Qw @ n))
    LM = float(np.ptp(np.stack([Qw @ u2, Qw @ v2], 1) @ ax))
    return float(np.sqrt((hP / hM) * (LP / LM))) if hM > 0 and LM > 0 else 1.0


@dataclass
class Placed:
    fid: str
    mesh_w: trimesh.Trimesh      # at the raw SAM 3D pose scale, in the scan world
    Q: np.ndarray                # surface samples (world)
    s_pose: float                # SAM 3D's own metric scale
    s_ext: float                 # the extent-matching scale the shipped fit uses (relative to the pose scale)
    conv: str
    elev_deg: float
    sec: float


def place_view(f: Frame, P: np.ndarray, n: np.ndarray, d: float, mode: str = "pm", n_samples: int = 6000) -> Placed | None:
    s = f.sam(mode)
    if s is None:
        return None
    m = clean_mesh(s.verts, s.faces)
    Q = np.asarray(trimesh.sample.sample_surface(m, n_samples, seed=0)[0])
    conv = f.best_conv(s, Q[:4000], P)
    Vw = f.sam_to_world(m.vertices, s, conv)
    Qw = f.sam_to_world(Q, s, conv)
    mw = trimesh.Trimesh(Vw, m.faces, process=False)
    cam = f.T_cw[:3, 3]
    cen = P.mean(0)
    rel = cam - cen
    elev = float(np.degrees(np.arcsin(np.clip((rel @ n) / np.linalg.norm(rel), -1, 1))))
    return Placed(f.id, mw, Qw, s.scale, ext_scale(Qw, P, n, d), conv, elev, s.sec)
