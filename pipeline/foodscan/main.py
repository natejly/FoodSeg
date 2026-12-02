"""The main path: scan directory -> per-item name, volume, mass, calories (result.json + overlay.png).

    python -m foodscan.main SCAN --out OUT_DIR [--names a,b] [--masks DIR]

Stages (all inside run_meal.run, with the fixed SETTINGS below): load + resolve poses (ARKit, pose refinement, or depth odometry
for TrueDepth) -> VLM naming -> SAM 3 image-mode segmentation -> lift -> verified volume stack -> envelope mass x bulk density ->
nutrition. `names` / `masks_dir` switch to oracle mode (no VLM, no SAM 3, no GPU): the geometry gate and the tests use it.
`recompute` re-prices an edited item list on CPU (rename -> new mass and nutrition from the stored volume).
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

SCHEMA_VERSION = 1
TRUEDEPTH_WARNING = "TrueDepth accuracy not yet measured"
KIND_WARNING = "volume computed for a different food type"
NUTRITION_PREFIX = "nutrition: "        # per-item warnings that a recompute rebuilds
PALETTE = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#42d4f4", "#f032e6", "#bfef45"]

# The verified final defaults (results/BEST_RESULTS.md section 3.1 "Final no-flag default" and section 8 "Flags" row "(none)";
# results/error_budget/FINAL_DEFAULTS.md section 2 "new no-flag defaults"). Passed to run_meal explicitly, so a later change
# of run_meal's own defaults cannot move the main path silently (tests/test_main_path.py compares both).
# Tie rule (spec "Calls made after the builder check"): the table as written; held-out simulator evidence beats the two real
# scans; the learned correction (RUNMEAL_LEARNED) and every opt-in stay out: noise_adapt (BEST_RESULTS s.8 / s.10a: "worse,
# must not become the default" on v5), partition nearest, amodal_fill, gravity gate shrink, halo_fix / mask_carve, sauce layer.
SETTINGS = {
    "seg_mode": "image",             # SAM 3 image mode: run_meal default and the mode the SAM 3 results were measured in (BEST_RESULTS "SAM 3 segmentation")
    "linker": "covote",              # run_meal default linker for image mode (BEST_RESULTS "SAM 3 segmentation")
    "merge": "name",                 # run_meal default. NOT "none": `--merge none` + "single food item" (31.4% strict) is dev-only,
                                     # opt-in and "default unchanged" in BEST_RESULTS "SAM 3 prompting"; it does not improve per-item
                                     # volume or group-sum error, so it is left out (spec: use it only if listed as verified)
    "simplify_names": False,         # segment.prompt_names default; the whole VLM name is the SAM 3 prompt (MERGE_VERIFY.md "Name truncation fix")
    "partition": "columns",          # BEST_RESULTS s.8: "nearest" is opt-in, not benchmarked
    "volume": "auto",                # BEST_RESULTS s.3.1 final default: carve stack with the auto gate
    "carve_legacy": False,           # BEST_RESULTS s.8: legacy is the pre-crash pipeline
    "carve_view_stride": 1,          # every view (FINAL_DEFAULTS.md s.2; VERIFY.md)
    "carve_shell_model": True,       # derived shell model (VERIFY.md)
    "carve_hidden_model": "frac",    # hidden-volume 'frac' (VERIFY.md)
    "pose_refine": True,             # BEST_RESULTS s.3.3 / s.8: default on; accepts 0% of clean scans, 96-100% of drifted ones
    "pose_refine_kw": {"use_masks": True, "raw": True, "stride": 2, "win": 5, "w_sil": 1, "w_obj": 1.0, "rule": "object"},
                                     # run_meal.POSE_REFINE_DEFAULT_KW; no noise_adapt (opt-in, worse on real scan 212836)
    "support_local": True,           # BEST_RESULTS s.8 default; FINAL_DEFAULTS.md Part A
    "dish_surface": "flat",          # BEST_RESULTS s.8 default; FINAL_DEFAULTS.md Part B2
    "mass_rule": "envelope",         # envelope volume x bulk density (BEST_RESULTS s.6; run_meal default)
    "voxel": 0.0015,                 # run_meal default TSDF voxel (m)
    "matching": "L1b",               # NOT a run_meal kwarg: foodscan/matching.py level of the name -> density row / FNDDS entry lookup. "L0" = the lookup as
                                     # before results/food_matching/RESULTS.md; "L1b" (L1 + generic bug classes: substitute / dish entries, function-word heads, common-food synonyms; results/food_matching/ADOPTED_L1B.md) is the default; "L1" (table-mapping bug fixes) was the default since results/food_matching/ADOPTED_L1.md (a correctness fix, not a significant benchmark win).
    "plated_stack": "auto",          # NOT a run_meal kwarg: the plated-meal switch. "auto" (default) = on for scans whose meta.json says scanMode "plated" / "meal", off otherwise (single-item scans and every scan without the field are unchanged); True / False force it. On applies PLATED_STACK below:
                                     # SAM 3 asked for "single food item" with merge "none" (seg-upgrade arm C1) + the learned volume correction. See results/plated_volume/FROZEN_STACK.md.
    "rename_fusion": True,           # NOT a run_meal kwarg: recompute() only. E1b rule F1 (results/user_hints/ADOPTED_F1.md): a generic or
                                     # unresolvable rename keeps the VLM name for the density + nutrition lookup; the display name is always the user's.
    "gpt_assist": False,             # NOT a run_meal kwarg. OPT-IN, OFF by default, and inert without per-request consent (consent_gpt / meta.json consentGpt): replaces ONLY kcal/g (+ macros) with
                                     # GPT's chosen FNDDS entry; mass, volume, density and kind stay the pipeline's. Falls back to L1 on any failure. results/agentic_food/GPT_ASSIST.md.
    "gpt_model": "gpt-6.2-sol",      # the TUNE pick of results/agentic_food/HYBRID.md; astra / -healthcare models are refused (gpt_assist.check_model)
    "kcal_fallback": "auto",         # NOT a run_meal kwarg; touches only items the table could not price (kcal None), never a name that matches. "auto" / True: LLM ingredient breakdown
                                     # (foodscan/kcal_fallback.py: shipped cache, else the naming stage's OpenAI-compatible endpoint if OPENAI_BASE_URL is set, else skipped), then the flagged
                                     # generic median; False: off (a miss stays kcal None and the run "partial", as before).
}

# Plated-meal stack (opt-in, SETTINGS["plated_stack"] / `--plated-stack`): overrides of the SETTINGS above. generic_prompt acts in live SAM 3 mode only (oracle masks ignore it).
# learned_correction = the frozen run_meal-trained checkpoint (results/plated_volume/FROZEN_STACK.md); a missing file is an error, never a silent skip.
PLATED_STACK_CKPT = Path(__file__).resolve().parents[2] / "results" / "plated_volume" / "frozen" / "stack_sam_v2.pkl"
PLATED_STACK_SHA256 = "f190d385eb2d7a910e44f2646dc2f73f6639d343d760c18bd8e0f76a6c6906dc"   # ADOPTED_STACK.md (timing-free retrain v2; v1 stack_sam.pkl 3c4b7ecd... is kept, not used); checked on every plated run (a retrained pickle must be adopted on purpose)
PLATED_STACK = {"merge": "none", "generic_prompt": "single food item", "learned_correction": PLATED_STACK_CKPT}


# Gate (SETTINGS["plated_stack"] == "auto"). First rule that applies wins:
#   1. --plated-stack / --no-plated-stack (or SETTINGS True / False): forced.
#   2. meta.json "scanMode" present: "plated" | "meal" = stack on, any other value = off (the capture app does not write it today).
#   3. otherwise the NAMES decide: >= GATE_MIN_ITEMS distinct food items = a plated meal = stack on, fewer = the unchanged single-item path.
#      Oracle --names: known up front. Live VLM naming: decided right after the naming stage (before SAM 3 / segmentation) through run_meal's plated_gate hook.
#      Oracle masks without names: no names to count, stays off.
# "Distinct food item" = a specific (non-GENERIC) name, de-duplicated after plural/case normalisation and when one name's words are a subset of another's ("chicken" / "grilled chicken
# breast"), minus names whose last word is a sauce / garnish ("gravy", "soy sauce", "parsley"): a steak with gravy and parsley counts 1. A VLM that lists a sauce under another word still
# triggers the stack on a one-item scan (unmeasured; the name-based rule has no validation on real scans). The decision and its reason are written to result.json "plated_gate".
GATE_MIN_ITEMS = 2
GARNISH_HEADS = frozenset({"sauce", "gravy", "dressing", "garnish", "glaze", "syrup", "ketchup", "mustard", "mayo", "mayonnaise", "salsa", "dip", "parsley", "cilantro", "chive",
                           "scallion", "herb", "seed", "seasoning", "salt", "drizzle"})     # last word of a name (normalised): "soy sauce" yes, "sesame chicken" no
GARNISH_NAMES = frozenset({"green onion", "spring onion", "lemon wedge", "lime wedge"})


def is_plated_scan(meta: dict | None) -> bool:
    """The capture's own declaration (meta.json "scanMode": "plated" | "meal")."""
    return str((meta or {}).get("scanMode", "")).lower() in ("plated", "meal")


def distinct_food_items(names) -> list[str]:
    """The distinct food items among VLM / oracle names (rule above): normalised names, sauce / garnish words and generic category words removed, subset names merged."""
    from .naming import _norm, specific_names
    out: list[tuple[frozenset, str]] = []
    for n in specific_names([str(x).strip().lower() for x in names or []]):
        w = _norm(n).split()
        if not w or w[-1] in GARNISH_HEADS or " ".join(w) in GARNISH_NAMES:
            continue
        ws = frozenset(w)
        if not any(ws <= o for o, _ in out):            # a repeat or a subset of a known item adds nothing; a superset replaces the shorter name
            out = [(o, lab) for o, lab in out if not o <= ws] + [(ws, " ".join(w))]
    return [lab for _, lab in out]


def gate_decision(plated_stack=None, meta: dict | None = None, names=None, defer: bool = False) -> dict:
    """{"plated": True | False | None, "source": ..., "reason": ...}. None = undecided until the VLM has named the scan (defer=True, auto mode, no names yet)."""
    on = SETTINGS["plated_stack"] if plated_stack is None else plated_stack
    if on != "auto":
        return {"plated": bool(on), "source": "flag" if plated_stack is not None else "settings", "reason": f"plated stack forced {'on' if on else 'off'}"}
    mode = str((meta or {}).get("scanMode", "")).strip()
    if mode:
        return {"plated": is_plated_scan(meta), "source": "scanMode", "scanMode": mode, "reason": f"meta.json scanMode {mode!r}"}
    if names:
        return names_decision(names, "names")
    if defer:
        return {"plated": None, "source": "vlm_names", "reason": "decided after the VLM naming stage"}
    return {"plated": False, "source": "default", "reason": "no scanMode, no names to count: unchanged single-item path"}


def names_decision(names, source: str) -> dict:
    items = distinct_food_items(names)
    on = len(items) >= GATE_MIN_ITEMS
    return {"plated": on, "source": source, "names": list(names), "distinct_items": items, "min_items": GATE_MIN_ITEMS,
            "reason": f"{len(items)} distinct food item(s) named, {'>=' if on else '<'} {GATE_MIN_ITEMS}: {'plated stack' if on else 'unchanged single-item path'}"}


def effective_settings(plated_stack: bool | None = None, meta: dict | None = None, names=None) -> dict:
    """SETTINGS with PLATED_STACK laid over them when the gate is on (gate_decision; an undecided gate counts as off).
    The returned "plated_stack" is the resolved bool, so result.json of a single-item scan has the same settings as before the switch existed."""
    on = bool(gate_decision(plated_stack, meta, names)["plated"])
    return {**SETTINGS, **(PLATED_STACK if on else {}), "plated_stack": on}


def _check_checkpoint(ckpt) -> None:
    if not Path(ckpt).is_file():
        raise FileNotFoundError(f"plated stack: learned-correction checkpoint not found: {ckpt}")
    if Path(ckpt) == PLATED_STACK_CKPT:
        import hashlib
        got = hashlib.sha256(PLATED_STACK_CKPT.read_bytes()).hexdigest()
        if got != PLATED_STACK_SHA256:
            raise RuntimeError(f"plated stack: checkpoint sha256 {got[:12]} != frozen {PLATED_STACK_SHA256[:12]} ({PLATED_STACK_CKPT})")


def _check_version(ckpt) -> None:
    """Refuse a checkpoint trained against another run_meal geometry (synth_learn.apply.check_version + FINGERPRINT_ALIASES) BEFORE any SAM 3 / lifting / volume work:
    run_meal's apply_learned raises the same VersionMismatch only after the whole pipeline ran, which leaves a plated scan with no result at all."""
    from synth_learn import rm_model
    from synth_learn.apply import VersionMismatch, check_version
    _, meta = rm_model.load_ckpt(ckpt)
    try:
        check_version({}, meta)
    except VersionMismatch as e:
        raise VersionMismatch(f"plated stack: {str(e).rsplit(';', 1)[0]}. To fix: verify the foodscan diff is geometry-neutral and add the current fingerprint to synth_learn.rm_features.FINGERPRINT_ALIASES "
                              "(or the file to FINGERPRINT_SKIP if it is not on the geometry path), or retrain the checkpoint; to run without the learned correction pass --no-plated-stack") from None


def _preflight_checkpoint(ckpt) -> None:
    """Everything that can refuse the learned-correction checkpoint, before the expensive stages: exists, frozen sha256, pipeline fingerprint accepted."""
    _check_checkpoint(ckpt)
    _check_version(ckpt)


def _learned_record(res: dict, decision: dict, ckpt) -> dict:
    """result.json "learned" (additive): whether the learned volume correction changed this scan's volumes, and if not why. The corrected volumes are items[].volume_ml."""
    if not decision.get("plated"):
        return {"applied": False, "reason": f"plated stack off ({decision.get('reason')})"}
    if res.get("status") == "naming_failed":
        return {"applied": False, "reason": "naming failed before the correction ran"}
    import hashlib
    raw = res.get("items", [])
    n = sum(1 for it in raw if it.get("learned_applied"))
    min_items = (res.get("learned") or {}).get("gate_min_items") or GATE_MIN_ITEMS
    out = {"applied": n > 0, "checkpoint_sha256": hashlib.sha256(Path(ckpt).read_bytes()).hexdigest()[:12], "n_items": len(raw), "n_items_corrected": n}
    if not n:
        out["reason"] = f"fewer than {min_items} kept items ({len(raw)})" if len(raw) < min_items else "no item passed the correction's own gate"
    return out


class _NamingGate:
    """run_meal's plated_gate hook for live VLM naming: called with the names right after the naming stage, returns the PLATED_STACK overrides (or {}); keeps the decision."""
    def __init__(self):
        self.overrides: dict = {}
        self.decision: dict | None = None

    def __call__(self, names) -> dict:
        self.decision = names_decision(names, "vlm_names")
        if self.decision["plated"]:
            _preflight_checkpoint(PLATED_STACK["learned_correction"])       # before SAM 3 / segmentation
            self.overrides = dict(PLATED_STACK)
        print("[plated gate]", self.decision["reason"])
        return self.overrides


# ponytail: run_meal.run is one monolith, so timings_s has the whole pipeline as one stage, not per stage; split it if run_meal grows hooks.


REPO_ROOT = Path(__file__).resolve().parents[2]


def _git_commit() -> str | None:
    """git HEAD, else the REVISION file deploy_demo_app.sh writes (the cluster copy has no .git)."""
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parent, capture_output=True,
                              text=True, timeout=10, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        try:
            return (REPO_ROOT / "REVISION").read_text().strip() or None
        except OSError:
            return None


def _num(x):
    return None if x is None else float(x)


GPT_FIELDS = ("gpt_name", "gpt_code", "gpt_model", "gpt_confidence")


def _gpt_pick(it: dict, name: str, consent_gpt: bool, crops, enabled: bool | None = None) -> dict | None:
    """GPT's FNDDS pick for the item, or None (assist off, no consent, no crops, or any failure: the caller keeps L1). Nothing is constructed or sent unless
    SETTINGS["gpt_assist"] AND consent_gpt. Sends only the item crops, its size and chart rows."""
    if not ((SETTINGS["gpt_assist"] if enabled is None else enabled) and consent_gpt and crops):
        return None
    from . import gpt_assist
    geom = {"carved": it["mass_volume_ml"], "fp": it["footprint_cm2"] or 0.0, "hh": it["height_mm"] or 0.0}
    return gpt_assist.assist(crops, [name], geom, model=SETTINGS["gpt_model"])


def _apply_gpt(it: dict, g: dict) -> None:
    """kcal/g and macros from GPT's entry at the item's own mass (mass_g is not touched)."""
    f, p = it["mass_g"] / 100.0, g["per100"]
    it.update(kcal=p["kcal"] * f, protein_g=p["protein_g"] * f, carb_g=p["carb_g"] * f, fat_g=p["fat_g"] * f, nutrition_source=f"gpt_fndds:{g['code']}",
              kcal_source="gpt", gpt_name=g["name"], gpt_code=g["code"], gpt_model=g["model"], gpt_confidence=g["confidence"],
              nutrition_provenance={"kind": "gpt"})


def _kcal_fallback_on() -> bool:
    return SETTINGS["kcal_fallback"] not in (False, "off", "false", "False", 0, None)


def _set_fallback_nutrition(it: dict, per100: dict, prov: dict, warn: str | None) -> None:
    """Nutrients of an item the table could not price, from kcal_fallback.price_per100's answer, at the item's own mass. Additive fields:
    nutrition_provenance {"kind": "table" | "llm_ingredients" | "generic" | "gpt" | "none", ...} (for llm_ingredients the ingredients with fractions and matched rows) and nutrition_per_100g."""
    f = it["mass_g"] / 100.0
    it.update(kcal=per100["kcal"] * f, protein_g=per100["protein_g"] * f, carb_g=per100["carb_g"] * f, fat_g=per100["fat_g"] * f, nutrition_source=per100["source"],
              nutrition_per_100g={k: per100[k] for k in ("kcal", "protein_g", "carb_g", "fat_g")}, nutrition_provenance=prov)
    if warn:
        it["warnings"].append(NUTRITION_PREFIX + warn)


def _nutrition_fallback(items: list[dict]) -> None:
    """main.run: every item with a mass but no kcal (the table matched nothing) goes down the chain LLM ingredient breakdown -> flagged generic median
    (kcal_fallback.price_per100). Items the table priced, and items without a mass (detection failures), are not touched. Every item gets nutrition_provenance."""
    from . import kcal_fallback, matching
    matching.set_level(SETTINGS["matching"])
    for it in items:
        if it.get("kcal") is None and it.get("mass_g") is not None and _kcal_fallback_on():
            name = it.get("lookup_name") or it["name"]
            per100, prov, warn = kcal_fallback.price_per100(name)
            if per100 is not None:
                it["warnings"] = [w for w in it["warnings"] if not w.startswith(NUTRITION_PREFIX + "no nutrition data")]
                _set_fallback_nutrition(it, per100, prov, warn)
            else:
                it["warnings"].append(NUTRITION_PREFIX + (warn or "no nutrition data"))
        it.setdefault("nutrition_provenance", {"kind": _kind_from_source(it)})


def _kind_from_source(it: dict) -> str:
    return "none" if it.get("kcal") is None else "generic" if it.get("nutrition_source") == "generic_fallback" else "gpt" if str(it.get("nutrition_source")).startswith("gpt_fndds") else "table"


def _nutrition_summary(items: list[dict]) -> dict:
    """result.json "nutrition_summary" (additive): items per provenance kind, and whether the dish totals are complete / exact. totals_incomplete: some item has no kcal
    at all (no mass or nothing priced it); totals_approximate: some item was priced by the LLM breakdown or the generic median rather than a table row."""
    kinds: dict[str, int] = {}
    for it in items:
        k = (it.get("nutrition_provenance") or {}).get("kind") or _kind_from_source(it)     # results stored before the fallback carry no provenance: derive it, never call a priced item "none"
        kinds[k] = kinds.get(k, 0) + 1
    return {"items_by_kind": kinds, "totals_incomplete": bool(kinds.get("none")), "totals_approximate": bool(kinds.get("llm_ingredients") or kinds.get("generic"))}


def _gpt_items(items: list[dict], scan_dir: Path, masks_dir: Path, consent_gpt: bool, enabled: bool) -> None:
    """main.run: GPT kcal/g for every priced item when assist is on and consented; each such item gets kcal_source "gpt" | "l1". Sequential (ponytail: 2 calls per item; thread it if meals get big)."""
    if not (enabled and consent_gpt):
        return
    from .gpt_assist import item_crops
    for it in items:
        it["kcal_source"] = "l1"
        if it.get("mass_g") is None:
            continue
        g = _gpt_pick(it, it["name"], True, item_crops(scan_dir, masks_dir, it["mask_ids"]), True)
        if g:
            _apply_gpt(it, g)


def _price(it: dict, consent_gpt: bool = False, crops=None) -> None:
    """Mass + nutrition of an item from its name and stored volume (the same calls run_meal makes). In place.
    With SETTINGS["gpt_assist"] and consent_gpt and crops, kcal/g (only) comes from GPT's FNDDS pick, else from L1 as always (kcal_source says which)."""
    from . import matching
    matching.set_level(SETTINGS["matching"])
    from .density_table import estimate_mass
    from .nutrition import generic_per100g, local_per100g
    it["warnings"] = [w for w in it.get("warnings", []) if not w.startswith(NUTRITION_PREFIX)]
    it["nutrition_per_100g"] = None
    for k in GPT_FIELDS:                    # a re-price (rename) drops a pick made for the old name; L1 until asked again
        it.pop(k, None)
    if "kcal_source" in it or (SETTINGS["gpt_assist"] and consent_gpt):
        it["kcal_source"] = "l1"
    if it["volume_envelope_ml"] <= 0:       # the mask missed the object top: a detection failure, never a 0 g answer
        it.update(mass_g=None, density_g_per_ml=None, mass_confidence=0.0, kcal=None, protein_g=None, carb_g=None, fat_g=None,
                  nutrition_source=None, nutrition_provenance={"kind": "none"})
        return
    name = it.get("lookup_name") or it["name"]          # absent on results from before the rename fusion: the shown name
    m = estimate_mass(name, None, it["mass_volume_ml"], it["footprint_cm2"], it["height_mm"])   # kind from the name (a rename changes it)
    it.update(kind=m["kind"], mass_g=float(m["mass_g"]), density_g_per_ml=float(m["density_used_g_ml"]),
              mass_confidence=_num(m.get("mass_confidence")))
    gpt = _gpt_pick(it, name, consent_gpt, crops)
    per100 = local_per100g(name) if name != "food" else generic_per100g()
    if gpt:
        return _apply_gpt(it, gpt)
    it.pop("nutrition_provenance", None)
    if per100 is None and _kcal_fallback_on():          # LLM ingredient breakdown, then the flagged generic median (kcal_fallback.price_per100)
        from . import kcal_fallback
        per100, prov, warn = kcal_fallback.price_per100(name)
        if per100 is not None:
            return _set_fallback_nutrition(it, per100, prov, warn)
        it.update(kcal=None, protein_g=None, carb_g=None, fat_g=None, nutrition_source=None, nutrition_provenance=prov)
        it["warnings"].append(f"{NUTRITION_PREFIX}no nutrition data for '{name}'")
        return
    if per100 is None:
        it.update(kcal=None, protein_g=None, carb_g=None, fat_g=None, nutrition_source=None, nutrition_provenance={"kind": "none"})
        it["warnings"].append(f"{NUTRITION_PREFIX}no nutrition data for '{name}'")
        return
    it["nutrition_provenance"] = {"kind": "generic" if per100["source"] == "generic_fallback" else "table"}
    f = it["mass_g"] / 100.0
    it.update(kcal=per100["kcal"] * f, protein_g=per100["protein_g"] * f, carb_g=per100["carb_g"] * f, fat_g=per100["fat_g"] * f,
              nutrition_source=per100["source"])
    if per100["source"] == "generic_fallback":
        it["warnings"].append(f"{NUTRITION_PREFIX}unnamed item, generic nutrition (low confidence)")


def _totals(items: list[dict]) -> tuple[dict, list[str]]:
    """Meal totals over items that have a value (None when there is no item at all), plus the 'totals exclude' warning."""
    keys = ("kcal", "protein_g", "carb_g", "fat_g", "mass_g")
    if not items:
        return {k: None for k in keys}, []
    t = {k: float(sum(it[k] for it in items if it.get(k) is not None)) for k in keys}
    skipped = [it["name"] for it in items if it.get("kcal") is None]
    return t, ([f"totals exclude {len(skipped)} item(s) without mass or nutrition data: {', '.join(skipped)}"] if skipped else [])


def _status(items: list[dict], base: str = "ok") -> str:
    if base != "ok" or not items or all(it.get("kcal") is None for it in items):
        return "failed"
    return "partial" if any(it.get("kcal") is None for it in items) else "ok"


def _meal_warnings(result: dict, items: list[dict]) -> list[str]:
    keep = [w for w in result.get("warnings", []) if not w.startswith("totals exclude")]
    return keep + _totals(items)[1]


def recompute(result: dict, renames: dict[int, str], deletes: set[int]) -> dict:
    """New result after the user renames or deletes items: mass and nutrition rerun from the stored volume (mass_volume_ml, the same volume the pipeline fed to the mass rule); geometry and masks are not
    recomputed (renaming does not fix a merged or split mask). A rename that changes the food kind adds KIND_WARNING.
    The shown `name` is always the user's; `lookup_name` (density + FNDDS) follows E1b rule F1 (name_fusion), `vlm_name` keeps the pipeline's
    name, `name_source` is "user" or "vlm_kept_more_specific". Items never renamed have neither field; the lookup then uses `name`."""
    from .name_fusion import USER, lookup_name
    out = copy.deepcopy(result)
    items = [it for it in out["items"] if it["id"] not in deletes]
    for it in items:
        new = (renames.get(it["id"]) or "").strip()      # empty: no change
        if not new or new == it["name"]:
            continue
        old_kind = it.get("kind")
        it.setdefault("vlm_name", it["name"])
        lookup, src = (lookup_name(it["vlm_name"], new) if SETTINGS["rename_fusion"] else (new, USER))
        it["name"], it["lookup_name"], it["name_source"] = new, lookup, src
        _price(it)
        if old_kind != it["kind"] and KIND_WARNING not in it["warnings"]:
            it["warnings"].append(KIND_WARNING)
    out["items"] = items
    out["totals"], _ = _totals(items)
    out["nutrition_summary"] = _nutrition_summary(items)
    out["warnings"] = _meal_warnings(out, items)
    if out["status"] in ("ok", "partial", "failed") and result["status"] != "naming_failed":
        out["status"] = _status(items)
        if not items and "no items left" not in out["warnings"]:
            out["warnings"].append("no items left")
    return out


def _mask_id_map(meta_ids, res: dict) -> dict[int, int]:
    """SAM mask label -> final item id (run_meal's id repair, then its same-name merge)."""
    sup = res.get("support", {})
    lift = {int(k): int(v) for k, v in (sup.get("lift", {}).get("merged_ids") or {}).items()}
    merge = {int(k): int(v) for k, v in (sup.get("merge", {}).get("merged") or {}).items()}
    out = {}
    for m in meta_ids:
        i = lift.get(m, m)
        out[m] = merge.get(i, i)
    return out


def _convert(res: dict, names_source: str, mask_map: dict[int, int]) -> list[dict]:
    items = []
    for k, r in enumerate(res["items"]):
        w = []
        if r.get("warning"):
            w.append(str(r["warning"]))
        if r.get("detection_failed"):
            w.append("detection failed: the mask missed the top of the object, no mass given")
        if r.get("nutrition_warning"):
            w.append(NUTRITION_PREFIX + r["nutrition_warning"])
        if r.get("nutrition_confidence") == "low":
            w.append(f"{NUTRITION_PREFIX}unnamed item, generic nutrition (low confidence)")
        items.append({
            "id": int(r["id"]), "name": r["name"], "name_source": names_source, "kind": r.get("kind"),
            "volume_ml": _num(r.get("volume_ml")), "volume_envelope_ml": _num(r["volume_envelope_ml"]),
            "mass_volume_ml": _num(r.get("mass_volume_ml", r["volume_envelope_ml"])),   # what the mass rule took (carved volume when carving ran)
            "footprint_cm2": _num(r.get("footprint_cm2")), "height_mm": _num(r.get("height_mm")),
            "mass_g": _num(r.get("mass_g")), "density_g_per_ml": _num(r.get("density_g_per_ml")),
            "kcal": _num(r.get("kcal")), "protein_g": _num(r.get("protein_g")), "carb_g": _num(r.get("carb_g")),
            "fat_g": _num(r.get("fat_g")), "nutrition_source": r.get("nutrition_source"),
            "mass_confidence": _num(r.get("mass_confidence")), "warnings": w, "mask_color": PALETTE[k % len(PALETTE)],
            "mask_ids": sorted(m for m, i in mask_map.items() if i == int(r["id"])) or [int(r["id"])],
        })
    return items


def _oracle_masks(masks_dir: Path, names: list[str] | None, out_dir: Path) -> Path:
    """masks_dir as given if it has instances.json; else a copy under out_dir with ids (ascending, food only) named from `names`."""
    if (masks_dir / "instances.json").exists():
        return masks_dir
    from PIL import Image
    ids = sorted({int(v) for p in masks_dir.glob("*.png") for v in np.unique(np.asarray(Image.open(p))) if 0 < v < 253})
    if len(ids) != len(names or []):
        raise ValueError(f"{masks_dir} has no instances.json and {len(ids)} mask ids, but {len(names or [])} names were given")
    dst = out_dir / "masks"
    dst.mkdir(parents=True, exist_ok=True)
    for p in masks_dir.glob("*.png"):
        shutil.copy(p, dst / p.name)
    (dst / "instances.json").write_text(json.dumps({str(i): {"name": n, "concept_index": 0, "mean_score": 1.0, "kind": "food"}
                                                    for i, n in zip(ids, names)}))
    return dst


def render_overlay(scan_dir: Path, result: dict, masks_dir: Path, out_png: Path) -> None:
    """Keyframe (the mask frame with most food pixels) with each item's mask tinted in its mask_color and its name drawn."""
    import cv2
    from PIL import Image
    to_item = {m: it for it in result["items"] for m in it.get("mask_ids", [it["id"]])}
    best = None
    for p in sorted(Path(masks_dir).glob("*.png")):
        m = np.asarray(Image.open(p))
        n = int(np.isin(m, list(to_item)).sum())
        if best is None or n > best[0]:
            best = (n, p, m)
    rgb_dir = Path(scan_dir) / "rgb"
    if best is None or not (rgb_dir / f"{best[1].stem}.jpg").exists():      # no masks (failed run): the middle frame, no tint
        jpgs = sorted(rgb_dir.glob("*.jpg"))
        img = np.asarray(Image.open(jpgs[len(jpgs) // 2]).convert("RGB")).copy()
        m = np.zeros(img.shape[:2], np.uint8)
    else:
        img = np.asarray(Image.open(rgb_dir / f"{best[1].stem}.jpg").convert("RGB")).copy()
        m = cv2.resize(best[2], img.shape[1::-1], interpolation=cv2.INTER_NEAREST)
    scale = max(img.shape[:2]) / 1000.0
    for it in result["items"]:
        sel = np.isin(m, [i for i in it.get("mask_ids", [it["id"]])])
        if not sel.any():
            continue
        col = np.array([int(it["mask_color"][j:j + 2], 16) for j in (1, 3, 5)], float)
        img[sel] = (0.5 * img[sel] + 0.5 * col).astype(np.uint8)
        ys, xs = np.nonzero(sel)
        pos = (int(xs.mean()), int(ys.mean()))
        for c, t in (((0, 0, 0), int(4 * scale) + 1), ((255, 255, 255), int(2 * scale) + 1)):
            cv2.putText(img, it["name"], pos, cv2.FONT_HERSHEY_SIMPLEX, 0.9 * scale, c, t, cv2.LINE_AA)
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img).save(out_png)


def run(scan_dir: Path, out_dir: Path, *, names: list[str] | None = None, masks_dir: Path | None = None, poses: str = "auto", plated_stack: bool | None = None, consent_gpt: bool | None = None) -> dict:
    """Run the main path on one scan; writes out_dir/result.json and out_dir/overlay.png and returns the result dict.
    names / masks_dir given: oracle mode, no VLM naming and no SAM 3 (names label masks that have no instances.json; without masks
    they are the run_meal no-mask item names). poses: Scan pose mode (loader: auto | arkit | odometry | refined | anchor); auto picks depth
    odometry for TrueDepth scans and ARKit runaways, so simulated scans with fast synthetic timestamps need poses="arkit". Otherwise VLM naming (naming.py openai backend, vLLM) + SAM 3 on the GPU.
    consent_gpt: the user agreed to send item crops to OpenAI (default: meta.json "consentGpt" is true). Only matters when SETTINGS["gpt_assist"] or meta.json "gptAssist" (the server sets both flags from one explicit request) is on."""
    scan_dir, out_dir = Path(scan_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    meta = json.loads((scan_dir / "meta.json").read_text())
    naming_err = None
    capture_mode = "truedepth" if meta.get("depthSource") == "truedepth" else "lidar"
    oracle = bool(names) or masks_dir is not None
    from . import run_meal                      # lazy: pulls in open3d; the GPU stages import torch / sam3 themselves
    from . import matching
    matching.set_level(SETTINGS["matching"])
    gate = None
    decision = gate_decision(plated_stack, meta, names, defer=not oracle)
    if decision["plated"] is None:              # live VLM naming: the gate fires inside run_meal once the names exist
        gate = _NamingGate()
    eff = {**SETTINGS, **(PLATED_STACK if decision["plated"] else {}), "plated_stack": bool(decision["plated"])}
    kw = {k: v for k, v in eff.items() if k not in ("seg_mode", "linker", "simplify_names", "rename_fusion", "matching", "plated_stack", "gpt_assist", "gpt_model", "kcal_fallback")}
    if kw.get("learned_correction") is not None:
        _preflight_checkpoint(kw["learned_correction"])                 # before any segmentation / lifting / volume work
    if oracle:
        if masks_dir is not None:
            masks_dir = _oracle_masks(Path(masks_dir), names, out_dir)
        res = run_meal.run(scan_dir, masks_dir=masks_dir, names=names or None, poses=poses, **kw)
        src = "vlm"                             # oracle names stand in for the VLM's
    else:
        masks_dir = out_dir / "masks"
        from .naming import NamingFailed
        try:
            res = run_meal.run(scan_dir, masks_dir=masks_dir, segment=True, vlm_names=True, require_names=True,
                               seg_mode=SETTINGS["seg_mode"], linker=SETTINGS["linker"], poses=poses, plated_gate=gate, **kw)
        except NamingFailed as e:      # raised before SAM 3 runs; a result is still written, loudly
            res, naming_err = {"status": "naming_failed", "items": []}, str(e)
        src = "vlm"
    t1 = time.time()
    if gate is not None:                        # record what the naming stage decided (naming failed: the hook never ran, off)
        decision = gate.decision or {"plated": False, "source": "vlm_names", "reason": "naming failed before the gate: unchanged path"}
        eff = {**SETTINGS, **(PLATED_STACK if decision["plated"] else {}), "plated_stack": bool(decision["plated"])}
    warnings = [TRUEDEPTH_WARNING] if capture_mode == "truedepth" else []
    base = res["status"]
    if naming_err:
        items = []
        warnings.append(f"naming failed: {naming_err} (is the vLLM server up?)")
    else:
        ids = []
        try:
            ids = [int(k) for k in json.loads((Path(masks_dir or scan_dir / "masks") / "instances.json").read_text())]
        except (OSError, ValueError):
            pass
        items = _convert(res, src, _mask_id_map(ids, res))
        if base != "ok":
            warnings.append(f"no usable food item ({base})")
        if res.get("dropped_items"):
            warnings.append("dropped small item(s): " + ", ".join(d["name"] for d in res["dropped_items"]))
    if items:
        _gpt_items(items, scan_dir, Path(masks_dir or scan_dir / "masks"), meta.get("consentGpt") is True if consent_gpt is None else consent_gpt,
                   SETTINGS["gpt_assist"] or meta.get("gptAssist") is True)
    _nutrition_fallback(items)
    totals, tw = _totals(items)
    warnings += tw
    status = "naming_failed" if base == "naming_failed" else _status(items, base)
    result = {"schema_version": SCHEMA_VERSION, "scan": scan_dir.name, "status": status, "capture_mode": capture_mode, "pose_source": res.get("pose_source"),
              "warnings": warnings, "plated_gate": decision, "learned": _learned_record(res, decision, eff.get("learned_correction") or PLATED_STACK_CKPT),
              "config": {"settings": eff, "git_commit": _git_commit()},
              "timings_s": {}, "totals": totals, "nutrition_summary": _nutrition_summary(items), "items": items}
    mdir = Path(masks_dir) if masks_dir else scan_dir / "masks"
    render_overlay(scan_dir, result, mdir, out_dir / "overlay.png")
    t2 = time.time()
    result["timings_s"] = {"pipeline": round(t1 - t0, 2), "overlay": round(t2 - t1, 2), "total": round(t2 - t0, 2)}
    (out_dir / "result.json").write_text(json.dumps(result, indent=1, default=str))   # config.settings carries the checkpoint Path when the plated stack is on
    return result


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="FoodScan main path: scan -> items, volume, mass, calories")
    ap.add_argument("scan")
    ap.add_argument("--out", required=True, help="output directory (result.json, overlay.png)")
    ap.add_argument("--names", default=None, help="oracle mode: comma-separated item names, skips VLM naming")
    ap.add_argument("--poses", default="auto", choices=["auto", "arkit", "odometry", "refined", "anchor"], help="Scan pose mode (default auto)")
    ap.add_argument("--masks", default=None, help="oracle mode: masks dir, skips SAM 3")
    ap.add_argument("--gpt-assist", action="store_true", help="OPT-IN: GPT picks the FNDDS entry (kcal/g only; mass stays ours). Also needs --consent-gpt or meta.json consentGpt, and OPENAI_API_KEY in the environment / .env")
    ap.add_argument("--consent-gpt", action="store_true", help="the user consents to sending item crops to OpenAI for --gpt-assist")
    ap.add_argument("--no-kcal-fallback", action="store_true", help="turn the calorie fallback off: an item the nutrition table cannot price stays kcal None (status partial) instead of an LLM ingredient breakdown / generic median")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plated-stack", action="store_true", help="force the plated-meal stack: SAM 3 'single food item' + merge none + learned volume correction (PLATED_STACK); default auto = scans with meta.json scanMode plated/meal")
    g.add_argument("--no-plated-stack", action="store_true", help="force the plated stack off, whatever the scan says")
    a = ap.parse_args(argv)
    SETTINGS["gpt_assist"] = SETTINGS["gpt_assist"] or a.gpt_assist
    if a.no_kcal_fallback:
        SETTINGS["kcal_fallback"] = False
    res = run(Path(a.scan), Path(a.out), names=[s.strip() for s in a.names.split(",")] if a.names else None,
              masks_dir=Path(a.masks) if a.masks else None, poses=a.poses, plated_stack=True if a.plated_stack else False if a.no_plated_stack else None,
              consent_gpt=True if a.consent_gpt else None)
    print(json.dumps({k: res[k] for k in ("status", "warnings", "totals")}, indent=1))
    if res["status"] in ("failed", "naming_failed"):
        sys.exit(1)


if __name__ == "__main__":
    main()
