"""Total-count mode of the count-aware stage.

The baseline's per-instance names are unreliable (the 2D name prompt fires on every item, e.g. three different
items all named 'egg'), so per-name merge/split destroys correct instances. Here structure depends only on the
oracle TOTAL number of items; names are only re-assigned afterwards by 2D name evidence (Hungarian).
"""
from __future__ import annotations

import numpy as np

from eval.segmethods.geom_stages import Ctx, _norm, contact_count, do_split, reassign_points


def assign_names(ctx: Ctx, want: dict, votes=None):
    from scipy.optimize import linear_sum_assignment
    ids = ctx.ids()
    slots = [n for n, c in want.items() for _ in range(c)]
    if not ids or not slots:
        return
    V = np.zeros((len(ids), len(slots)))
    for a, i in enumerate(ids):
        v = (votes or {}).get(i) or {ctx.names.get(i, "?"): 1.0}
        tot = max(sum(v.values()), 1e-9)
        for b, n in enumerate(slots):
            V[a, b] = sum(px for k, px in v.items() if _norm(k) == n) / tot
    r, c = linear_sum_assignment(-V)
    for a, b in zip(r, c):
        ctx.names[ids[a]] = slots[b]


def stage_count_total(ctx: Ctx, want: dict, votes=None, split="watershed", merge_contact=0.02, min_inst_pts=30,
                      frag_abs=150, frag_frac=0.10, do_split_=True, do_merge=True, rename=True):
    log = {"merged": 0, "dropped": 0, "split": 0}
    want = {_norm(k): int(v) for k, v in want.items()}
    T = sum(want.values())

    def npts(i):
        return int((ctx.lab == i).sum())

    for i in ctx.ids():
        if npts(i) < min_inst_pts:
            ctx.lab[ctx.lab == i] = 0
            log["dropped"] += 1
    guard = 0
    while do_merge and len(ctx.ids()) > T and guard < 40:
        guard += 1
        ids = ctx.ids()
        sizes = {i: npts(i) for i in ids}
        med = float(np.median(list(sizes.values())))
        small = min(ids, key=sizes.get)
        if sizes[small] < max(frag_abs, frag_frac * med):
            idx = np.nonzero(ctx.lab == small)[0]
            ctx.lab[idx] = 0
            reassign_points(ctx, idx)
            log["dropped"] += 1
            continue
        best = None
        for a in range(len(ids)):
            for b in range(a + 1, len(ids)):
                ca, cb = contact_count(ctx, ids[a], ids[b])
                frac = max(ca / max(sizes[ids[a]], 1), cb / max(sizes[ids[b]], 1))
                same = _norm(ctx.names.get(ids[a])) == _norm(ctx.names.get(ids[b]))
                key = (frac >= merge_contact, same, frac)
                if best is None or key > best[0]:
                    best = (key, ids[a], ids[b])
        _, a, b = best
        keep, gone = (a, b) if sizes[a] >= sizes[b] else (b, a)
        ctx.lab[ctx.lab == gone] = keep
        log["merged"] += 1
    guard = 0
    while do_split_ and len(ctx.ids()) < T and guard < 20:
        guard += 1
        ids = ctx.ids()
        if not ids:
            break
        i = max(ids, key=npts)
        idx = np.nonzero(ctx.lab == i)[0]
        if len(idx) < 80:
            break
        part = do_split(ctx.P[idx], ctx.hs[idx], 2, split)
        nxt = max(list(ctx.names) + ids + [0]) + 1
        sel = idx[part == 1]
        if len(sel) == 0:
            break
        ctx.lab[sel] = nxt
        ctx.names[nxt] = ctx.names.get(i, "?")
        log["split"] += 1
    if rename:
        assign_names(ctx, want, votes)
    ctx.diag["count"] = log
