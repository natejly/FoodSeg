"""voldial_knobs: the knob sets of the volume-dial study (docs/VOL_DIAL.md section 0.3): which shipped constant each knob overrides, how it is overridden at run time, and the hash of a resolved set.

Nothing under pipeline/foodscan/ is edited or added.  A knob set is a dict of overrides; `resolve` fills the stock values, validates them and resolves the pose-refinement order for the mask source;
`knob_hash` is the sha1 (12 hex digits) of the canonical JSON of the resolved settings, so two names that resolve to the same settings have the same hash.  The STOCK knob set is applied with no
wrapper and no extra keyword at all (`run_kwargs` returns {} and `applied` patches nothing): the stock cell is the unmodified shipped call.

    knob            stock   family  override at run time
    shell_scale     1.0     F4      run_meal.run keyword carve_shell_model_scale
    margin_k        1.0     F5      keyword carve_margin_k                        (margin = max(floor, k x sigma_hat), volume.CARVE_MARGIN_K)
    margin_floor_mm 1.0     F5      keyword carve_margin_floor_mm                 (volume.CARVE_MARGIN_FLOOR = 0.001 m)
    vote_frac       0.05    F5      module global foodscan.volume.CARVE_VOTE_FRAC (and foodscan.partition's own import of it), read at call time; restored on exit
    hidden_scale    1.0     F3      wrapper on foodscan.hull_excess.excess_ml (looked up at call time inside run_meal): clip(scale x shipped subtraction, 0, 0.5 x carved)
    refine_order    source  F6      "masks_first" = no override; "automatic" = support_local False + the maskless pose-refinement keywords of eval.rmask_dev ("live" path);
                                    "source" = the native order of the mask source; "other" = the opposite (not applicable at the rungs P and NP: no refinement there)
F7 (silhouette carving) is not built (docs/VOL_DIAL.md 0.6): its keys raise NotImplementedError.
"""
from __future__ import annotations

import contextlib
import hashlib
import json

import numpy as np

STOCK = {"refine_order": "source", "hidden_scale": 1.0, "shell_scale": 1.0, "margin_k": 1.0, "margin_floor_mm": 1.0, "vote_frac": 0.05}
NUMERIC = ("hidden_scale", "shell_scale", "margin_k", "margin_floor_mm", "vote_frac")
FAMILY_OF = {"hidden_scale": "F3", "shell_scale": "F4", "margin_k": "F5", "margin_floor_mm": "F5", "vote_frac": "F5", "refine_order": "F6"}
F7_KEYS = ("sil_dilate_px", "sil_min_views")
ORDERS = ("source", "other", "masks_first", "automatic")
SOURCES = ("gt", "sam", "real")                                     # mask sources: GT masks, the SAM 3 replay / saved chain masks, the real scans' stored masks
NATIVE_ORDER = {"gt": "masks_first", "sam": "automatic", "real": "masks_first"}
MASKLESS_REFINE = {"raw": True, "stride": 2, "win": 5, "w_sil": 0.0, "rule": "depth"}     # = eval.rmask_dev.MASKLESS_REFINE = the maskless branch of run_meal's pose refinement (asserted in the tests)
HIDDEN_CLIP = 0.5                                                    # hull_excess.excess_ml never subtracts more than this share of the carved volume
BOUNDS = {"hidden_scale": (0.0, 4.0), "shell_scale": (0.0, 4.0), "margin_k": (0.05, 4.0), "margin_floor_mm": (0.0, 10.0), "vote_frac": (0.0, 1.0)}


def validate(knobs: dict | None) -> dict:
    """The overrides as a clean dict (floats for numeric knobs); unknown names, out-of-range values and F7 keys raise."""
    out: dict = {}
    for k, v in (knobs or {}).items():
        if k in F7_KEYS:
            raise NotImplementedError(f"knob {k}: F7 (silhouette carving) is not built; docs/VOL_DIAL.md 0.6 builds it only if the round-1 trigger fires")
        if k not in STOCK:
            raise ValueError(f"unknown knob {k!r}; known: {sorted(STOCK)}")
        if k == "refine_order":
            if v not in ORDERS:
                raise ValueError(f"refine_order must be one of {ORDERS}, got {v!r}")
            out[k] = v
            continue
        x = float(v)
        lo, hi = BOUNDS[k]
        if not (lo <= x <= hi) or not np.isfinite(x):
            raise ValueError(f"knob {k} = {v!r} outside [{lo}, {hi}]")
        out[k] = x
    return out


def resolve(knobs: dict | None, source: str = "gt", rung: str = "B") -> dict:
    """The full settings: stock values filled in, refine_order resolved to 'masks_first' / 'automatic' for the mask source ('n/a' at the rungs P and NP, where a request other than 'source' raises)."""
    if source not in SOURCES:
        raise ValueError(f"source must be one of {SOURCES}, got {source!r}")
    r = {**STOCK, **validate(knobs)}
    native = NATIVE_ORDER[source]
    other = "automatic" if native == "masks_first" else "masks_first"
    if rung in ("P", "NP"):
        if r["refine_order"] != "source":
            raise ValueError(f"refine_order {r['refine_order']!r} is not applicable at rung {rung} (no pose refinement)")
        r["refine_order"] = "n/a"
    else:
        r["refine_order"] = {"source": native, "other": other}.get(r["refine_order"], r["refine_order"])
    return r


def stock_resolved(source: str = "gt", rung: str = "B") -> dict:
    return resolve({}, source, rung)


def is_stock(resolved: dict, source: str = "gt", rung: str = "B") -> bool:
    return resolved == stock_resolved(source, rung)


def knob_hash(resolved: dict) -> str:
    """sha1 (12 hex digits) of the canonical JSON of the resolved settings."""
    canon = {k: (float(v) if k in NUMERIC else v) for k, v in sorted(resolved.items())}
    return hashlib.sha1(json.dumps(canon, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:12]


def changes(resolved: dict, source: str = "gt", rung: str = "B") -> dict:
    """{knob: (stock value, value)} of the settings that differ from stock."""
    s = stock_resolved(source, rung)
    return {k: (s[k], resolved[k]) for k in s if resolved[k] != s[k]}


def run_kwargs(resolved: dict, source: str = "gt", rung: str = "B", entry_order: str | None = None) -> dict:
    """Extra keyword arguments for foodscan.run_meal.run: only the settings that differ from stock (stock -> {}).  `entry_order` is the order the ENTRY gives by itself ('masks_first' when the masks are supplied
    up front: GT masks, the real stored masks, saved chain masks; 'automatic' for the SAM 3 replay, where the masks are produced after the refinement); default = the native order of the mask source.  The order
    keywords are emitted when the requested order differs from the entry's; masks first on an automatic entry has no keyword and raises (supply saved masks: the `samdir` entry)."""
    kw: dict = {}
    ch = changes(resolved, source, rung)
    if "margin_k" in ch:
        kw["carve_margin_k"] = float(resolved["margin_k"])
    if "margin_floor_mm" in ch:
        kw["carve_margin_floor_mm"] = float(resolved["margin_floor_mm"])
    if "shell_scale" in ch:
        kw["carve_shell_model_scale"] = float(resolved["shell_scale"])
    order = resolved.get("refine_order")
    entry = entry_order or NATIVE_ORDER[source]
    if order in ("masks_first", "automatic") and order != entry:
        if order == "masks_first":
            raise NotImplementedError("masks first on the SAM 3 replay entry: supply the saved masks of a replay run (masks 'samdir') instead")
        kw["support_local"] = False
        kw["pose_refine_kw"] = dict(MASKLESS_REFINE)
    return kw


def scaled_excess(orig, scale: float):
    """A replacement for hull_excess.excess_ml with the same signature that returns clip(scale x shipped subtraction, 0, HIDDEN_CLIP x carved_ml)."""
    def excess_ml(kind, f, carved_ml, all_views=False, model=None):
        x = float(orig(kind, f, carved_ml, all_views, model))
        return float(np.clip(scale * x, 0.0, HIDDEN_CLIP * carved_ml))
    excess_ml._voldial_scale = float(scale)
    return excess_ml


@contextlib.contextmanager
def applied(resolved: dict, source: str = "gt", rung: str = "B", entry_order: str | None = None):
    """Install the module-level overrides of the resolved settings (vote fraction, hidden scale), yield the run_meal keyword overrides, restore everything on exit.  Stock on the GT entry: patches nothing, yields {}."""
    ch = changes(resolved, source, rung)
    kw = run_kwargs(resolved, source, rung, entry_order)
    restore = []
    try:
        if "vote_frac" in ch:
            import foodscan.volume as V
            try:
                import foodscan.partition as PA                       # imported BEFORE anything is patched: its `from .volume import CARVE_VOTE_FRAC` copies the value at import time
            except ImportError:
                PA = None
            restore.append((V, "CARVE_VOTE_FRAC", V.CARVE_VOTE_FRAC))
            if PA is not None:
                restore.append((PA, "CARVE_VOTE_FRAC", PA.CARVE_VOTE_FRAC))
                PA.CARVE_VOTE_FRAC = float(resolved["vote_frac"])
            V.CARVE_VOTE_FRAC = float(resolved["vote_frac"])
        if "hidden_scale" in ch:
            import foodscan.hull_excess as HE
            restore.append((HE, "excess_ml", HE.excess_ml))
            HE.excess_ml = scaled_excess(HE.excess_ml, float(resolved["hidden_scale"]))
        yield kw
    finally:
        for mod, name, val in reversed(restore):
            setattr(mod, name, val)


# ---------------------------------------------------------------------------------------------------- the declared grids (docs/VOL_DIAL.md 0.6)
def knob_name(over: dict) -> str:
    """A deterministic short name of a set of overrides: 'stock' or the non-stock settings joined by '_' (hs0.5_ss2_mk0.75_vf0.1_ro-other)."""
    ab = {"hidden_scale": "hs", "shell_scale": "ss", "margin_k": "mk", "margin_floor_mm": "mf", "vote_frac": "vf"}
    over = validate(over)
    parts = []
    for k in ("hidden_scale", "shell_scale", "margin_k", "margin_floor_mm", "vote_frac"):
        if k in over and over[k] != STOCK[k]:
            parts.append(f"{ab[k]}{over[k]:g}")
    if "refine_order" in over and over["refine_order"] != "source":
        parts.append("ro-" + over["refine_order"].replace("_", ""))
    return "_".join(parts) if parts else "stock"


def round2a_knobsets() -> dict[str, dict]:
    """The single-family knob sets of stage 2a (docs/VOL_DIAL.md 0.6): F3 {0, 0.5, 1.5}, F4 {0, 0.5, 1.5, 2}, F5 margin {0.75, 0.5} x vote {0.05, 0.10} minus stock, F6 'other'; plus stock."""
    sets: list[dict] = [{}]
    sets += [{"hidden_scale": v} for v in (0.0, 0.5, 1.5)]
    sets += [{"shell_scale": v} for v in (0.0, 0.5, 1.5, 2.0)]
    sets += [{"margin_k": m, "vote_frac": vf} for vf in (0.05, 0.10) for m in (1.0, 0.75, 0.5) if (m, vf) != (1.0, 0.05)]
    sets += [{"refine_order": "other"}]
    return {knob_name(s): validate(s) for s in sets}


def family_of_set(over: dict) -> str:
    """'F3' ... 'F6' for a single-family knob set, 'combined' for several families, 'stock' for none."""
    fams = {FAMILY_OF[k] for k, v in validate(over).items() if v != STOCK[k]}
    return "stock" if not fams else fams.pop() if len(fams) == 1 else "combined"
