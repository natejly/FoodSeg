"""Run `foodscan.run_meal.run` unchanged and capture, per item, the inputs/outputs of its carve call (without editing foodscan):
`carve_item_volume` (as imported into run_meal) and `volume.carve_interface` are wrapped for the duration of the call.

    caps, result = run_with_capture(scan_dir, **run_kwargs)
Each capture: item_pts, plane, views, margin, min_votes, grid (keep, cand, occ, ii, jj, nh, uv0, vox), iface_args (keep0 ...), v_raw.
"""
from __future__ import annotations

from contextlib import contextmanager

import numpy as np


@contextmanager
def capture():
    from foodscan import run_meal as RM
    from foodscan import volume as V
    caps: list[dict] = []
    orig_item, orig_iface = RM.carve_item_volume, V.carve_interface
    state: dict = {}

    def iface_wrap(keep, keep0, cand, shape2, ii, jj, nh, uv0, plane, vox, *a, **k):
        state["iface_args"] = {"keep0": keep0.copy()}
        return orig_iface(keep, keep0, cand, shape2, ii, jj, nh, uv0, plane, vox, *a, **k)

    def item_wrap(item_pts, plane, views, owner=None, item_id=None, *a, **k):
        state.clear()
        v, info = orig_item(item_pts, plane, views, owner, item_id, *a, **k)
        caps.append(dict(item_pts=np.asarray(item_pts), plane=plane, views=views, margin=k.get("margin", 0.002), item_id=item_id,
                         min_votes=info.get("min_votes"), grid=info.get("grid"), iface_args=state.get("iface_args"), v_raw=v))
        return v, info

    RM.carve_item_volume, V.carve_interface = item_wrap, iface_wrap
    try:
        yield caps
    finally:
        RM.carve_item_volume, V.carve_interface = orig_item, orig_iface


# the pinned configuration of the snapshot-immune carve default (results/sam3d_fuse/README.md): carve stack defaults, nothing in flux
PINNED = dict(pose_refine=False, support_local=False, dish_surface="off", fuse_stride=2, fuse_min_conf=2, volume="auto", nutrition=False, poses="arkit")


def run_with_capture(scan_dir, masks_dir=None, names=None, **kw):
    from foodscan.run_meal import run
    args = dict(PINNED)
    args.update(kw)
    with capture() as caps:
        res = run(scan_dir, masks_dir=masks_dir, names=names, **args)
    return caps, res
