"""Opt-in learned hidden-volume add for items that touch / sit under a neighbour (`run_meal --amodal-fill CKPT`; default OFF).

The model is the frozen amodal U-Net of pipeline/amodal (3-seed ensemble, 1.10 M parameters per net, trained on nvpilot_v3 TRAIN scenes only;
checkpoint = results/sam3d_synth/v3/amodal_frozen.json -> run3b/model.pt, hidden-cell threshold 0.3 and the kcal scalar are stored in it).
Per item it predicts the amodal footprint and per-cell top / bottom height from the item's own table-plane height-map crop; the hidden columns
(predicted footprint cells the item is not observed in, within one 3 mm cell of another food item's observed cells) are added to the item's
volume. An item with no other food item in its 128 x 128 (38 cm) crop gets exactly 0 mL, so single-item scans are untouched by construction.

Class gate (decided on v3 val+test only, see results/error_budget/SYNTH_HIDDEN.md): items of kind 'leaf' or 'topping' (density_table.infer_kind)
are skipped, because their volume is already an envelope / thin-film quantity and the add made 12 of 13 leafy and 6 of 7 topping items worse on v3.
No parameter is fitted here: threshold, kcal and the network weights come from the checkpoint.
"""
from __future__ import annotations

import numpy as np

SKIP_KINDS = ("leaf", "topping")


def load_model(path):
    import torch
    try:
        from amodal.train import UNet, dev
    except ModuleNotFoundError:
        from pipeline.amodal.train import UNet, dev
    ck = torch.load(path, map_location=dev)
    nets = []
    for s in ck["sds"]:
        m = UNet(c=ck["c"]).to(dev)
        m.load_state_dict(s)
        nets.append(m.eval())
    return nets, float(ck["thr"]), float(ck["kcal"])


def hidden_added_ml(xyz: np.ndarray, lab: np.ndarray, plane, item_ids, model) -> dict[int, float]:
    """{item id: gated hidden-column volume in mL}. `lab` = per-point labels (items > 0, background >= 252), `plane` = foodscan.volume.Plane."""
    import torch
    try:
        from amodal.features import crop_inputs
        from amodal.train import dev, volumes
    except ModuleNotFoundError:
        from pipeline.amodal.features import crop_inputs
        from pipeline.amodal.train import dev, volumes
    nets, thr, kcal = model
    out: dict[int, float] = {}
    for i in item_ids:
        x, _ = crop_inputs(xyz, lab, plane, int(i))
        if x is None:
            out[int(i)] = 0.0
            continue
        xt = torch.tensor(x.astype(np.float16).astype(np.float32))[None].to(dev)      # features are stored as float16 in training
        with torch.no_grad():
            o = torch.stack([m(xt) for m in nets]).mean(0)
        out[int(i)] = float(volumes(o, xt, kcal, thr)[1].sum())
    return out


def apply_amodal_fill(items: list[dict], xyz: np.ndarray, lab: np.ndarray, plane, ckpt, skip_kinds=SKIP_KINDS) -> dict:
    """Add the hidden columns to every non-skipped item of a run_meal result in place; returns a small info dict for reg_info."""
    model = load_model(ckpt)
    add = hidden_added_ml(xyz, lab, plane, [it["id"] for it in items if it.get("kind") not in skip_kinds], model)
    for it in items:
        a = add.get(int(it["id"]), 0.0)
        it["amodal_added_ml"] = a
        if a > 0:
            it["volume_ml_before_amodal"] = it["volume_ml"]
            it["volume_ml"] = float(it["volume_ml"]) + a
            if "mass_volume_ml" in it:
                it["mass_volume_ml"] = float(it["mass_volume_ml"]) + a
    return {"ckpt": str(ckpt), "skip_kinds": list(skip_kinds), "added_ml_total": float(sum(add.values()))}
