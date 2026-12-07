"""namer2_price: from a name to a number, and from numbers to the per-plate value (track MAIN/namer2, docs/NAMER2.md 0.2, 0.5, 0.7).

    python3 -I pipeline/eval/namer2_price.py identity --sets val dev [sealed] --out DIR [--cache FILE] [--B 10000]
        the identity checks of docs/NAMER2.md 0.7 on the FROZEN1 rows of each set: writes DIR/identity_<set>.json and .md with PASS / FAIL per check and counts; exit code 1 on any FAIL
        (a) match_level(pred_name, true_name) exact / price of every scored row = the published rows_items.csv columns
        (b) the full-plate value of every kcal-population plate = the published tot_k_ape (1e-9); its median and 95 % scene-clustered interval = summary.json (frozen_score.boot1, B 10000, seed 0)
        (c) price_row(row, own pred_name) = pred_kcal for every scored, fragment and extra row that has one (relative 1e-9 for rows priced from a table row; amendment A1 of docs/NAMER2.md: relative 1e-12 for
            rows priced from the cached fallback, was "equal": the builtin sum() of foodscan.kcal_fallback is compensated from Python 3.12 on, so an older interpreter differs in the last digit; amendment A4:
            below 3.12 setup_pricing gives foodscan.kcal_fallback the 3.12 sum, so these rows are bit-equal on every interpreter and the tolerance of A1 is not needed any more, it stays as written)
        (d) O2: price_row(row, true_name) against the ORN_T2 row of the same (scene, gid) where the volumes are equal: a REPORT with counts (ORN_T2 re-runs SAM with the oracle names, some masks differ)
    python3 -I pipeline/eval/namer2_price.py merge-caches [--out FILE] [--inputs FILE ...]
        the per-run kcal fallback caches (val, dev, sealed) merged into one cache for pricing; conflicts (the same key with two different answers) are reported and make the exit code 1

WHAT AN ARM CHANGES.  Only the NAME of an item of FROZEN-1's T2 run; masks, crops and volumes stay.  `price_row(row, name)` re-prices a collector row (scored, fragment or extra of eval.valdev_kcal's
kcal_inputs.csv) under `name` with the pipeline's OWN code (no formula is re-implemented): the item dict a rename has (name, volume_envelope_ml, footprint_cm2, height_mm, warnings [] and the mass volume of
the NEW kind) goes through foodscan.main._price, exactly what eval.frozen_run._reprice does inside the frozen chain.
  * new kind = foodscan.density_table.infer_kind(name, None)[0].
  * mass volume.  A row on the carve path has mass_volume_ml == volume.carved_mass_volume(pred_volume_ml, pred_kind) (relative 1e-6): it gets carved_mass_volume(pred_volume_ml, new kind) (carved volume x 1.28
    for kind single, else the carved volume).  A plane-closed row (the two differ) keeps its stored mass volume (= its envelope).  The rule is checked by the identity run (the carve flag of the published
    rows_scenes.csv where it exists; the own-name identity (c); the oracle report (d)).
  * settings of the e2e runs: matching level L1b, kcal fallback "auto" in CACHE-ONLY mode: a name without a table row takes the cached LLM ingredient breakdown of the merged cache (KCAL_FALLBACK_CACHE,
    foodscan.kcal_fallback); no LLM call can happen (OPENAI_BASE_URL is unset and every ask() is handed a chat function that refuses); a name that is neither in the table nor in the cache is NOT priced by the
    generic median: price_row returns None and puts the name into the `missing` set the caller passed (it must go to the cluster's fallback job first).  Names of the generic category words and the literal
    "food" are priced by the generic median without an LLM, as in the pipeline (not missing).
THE PLATE VALUE.  plate_values builds the scorer's own records (eval.kcal_e2e_plated.scene_record's format) from the collector rows and calls eval.kcal_e2e_plated.arm_values; no |pred - true| / true is written here.

Every function is pure apart from the process-wide pipeline settings that setup_pricing fixes; heavy imports (numpy, foodscan, the scorer) are inside functions.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import json
import os
import sys
import types
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import namer2_core as K  # noqa: E402
from eval import namer2_data as D  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CACHE_DIR = K.NM2 / "caches"
ALL_CACHE = CACHE_DIR / "kcal_cache_all.json"
SET_CACHES = {s: CACHE_DIR / f"{s}_kcal_cache.json" for s in K.SETS}
PUBLISHED = {"val": REPO / "results/frozen/val", "dev": REPO / "results/frozen/dev", "sealed": REPO / "results/confirm/main"}
TOL_CARVE = 1e-6              # relative: mass_volume_ml == carved_mass_volume(pred_volume_ml, pred_kind)
TOL_PLATE = 1e-9              # absolute, percent points: a plate value against the published tot_k_ape, the median and interval against summary.json
TOL_PRICE = 1e-9              # relative: a re-priced own name against pred_kcal (rows priced from a table row)
TOL_O2 = 1e-6                 # relative: O2 against the ORN_T2 row
TOL_VOLUME = 1e-9             # relative: "the same volume" of a FROZEN1 and an ORN_T2 row
TOL_ULP = 1e-12               # relative: a difference of a few units in the last place (classification of a failing fallback row; with amendment A1 no failing row can be below it)
TOL_FALLBACK = 1e-12          # relative: a re-priced own name against pred_kcal for rows priced from the cached fallback (docs/NAMER2.md amendment A1; before A1: equal)
HOLDS = ("keep", "drop", "only")
_STATE: dict = {}
_SHIM = {"enabled": True}     # amendment A4: False only inside without_sum_shim() (the evidence tool's passes "as before A4"); every other caller gets the 3.12 sum below 3.12
_CARVED: list = []


# ------------------------------------------------------------------------------------------------------------------------------ small helpers
def _f(x):
    """float of a CSV cell / number, None for an empty cell or None."""
    if x is None or (isinstance(x, str) and not x.strip()):
        return None
    return float(x)


def _rel(a: float, b: float) -> float:
    return abs(a - b) / max(abs(a), abs(b), 1e-300) if a != b else 0.0


def has_item(row: dict) -> bool:
    """True when the collector row has a predicted item (a scored row that was found, a fragment, an extra) with an envelope volume."""
    return _f(row.get("pred_item")) is not None and _f(row.get("volume_envelope_ml")) is not None


def _carved_fn():
    """foodscan.volume.carved_mass_volume, the pipeline's own function.  foodscan.volume imports open3d at module level for geometry this module never calls; where open3d is not installed (this machine)
    a stand-in module is registered for the duration of that import ONLY and removed again together with the half-working foodscan.volume (the precedent is eval.lidarsim_labelfree), so nothing else in
    the process sees either."""
    if _CARVED:
        return _CARVED[0]
    try:
        from foodscan.volume import carved_mass_volume as fn
    except ModuleNotFoundError as e:
        if e.name != "open3d":
            raise
        stub = types.ModuleType("open3d")
        sys.modules["open3d"] = stub
        try:
            from foodscan.volume import carved_mass_volume as fn
        finally:
            if sys.modules.get("open3d") is stub:
                del sys.modules["open3d"]
            sys.modules.pop("foodscan.volume", None)
            pkg = sys.modules.get("foodscan")
            if pkg is not None and hasattr(pkg, "volume"):
                delattr(pkg, "volume")
    _CARVED.append(fn)
    return fn


# ------------------------------------------------------------------------------------------------------------------------------ pricing environment, caches
def install_sum_shim(KF=None, version=None) -> bool:
    """Amendment A4 of docs/NAMER2.md: when the interpreter is older than 3.12 (`version`, default sys.version_info), give the module `foodscan.kcal_fallback` (`KF`) a module-level `sum` that reproduces
    CPython 3.12's compensated float sum (eval.namer2_sum312.sum312), so that the mass-weighted mean of a cached ingredient breakdown is computed as in the pipeline of record (the cluster's CPython 3.12).
    A no-op from 3.12 on; installing twice is harmless; nothing under pipeline/foodscan/ is edited.  True when the shim is installed afterwards."""
    from eval import namer2_sum312 as S3
    if KF is None:
        from foodscan import kcal_fallback as KF
    return S3.install(KF, version, _SHIM["enabled"])


@contextlib.contextmanager
def without_sum_shim():
    """EVIDENCE ONLY (docs/NAMER2.md A4 (ii) and (iii)): inside the block the shim is removed and setup_pricing does not install it, so `foodscan.kcal_fallback` uses the builtin sum() of this interpreter, as
    the work did before A4.  Never used by the scorer."""
    from foodscan import kcal_fallback as KF
    _SHIM["enabled"] = False
    install_sum_shim(KF)
    try:
        yield
    finally:
        _SHIM["enabled"] = True
        install_sum_shim(KF)


def setup_pricing(cache=None, force: bool = False) -> dict:
    """Fix the pipeline settings of the e2e runs (eval.cropname_core.setup_pricing: matching L1b, kcal fallback auto, NAMING_MODEL of the cache keys, KCAL_FALLBACK_CACHE = `cache`, OPENAI_BASE_URL unset) and
    forget the in-process fallback cache when the cache file changes (or `force`).  `cache` = the merged cache (default ALL_CACHE); a missing file is an error (every name would silently be 'missing').
    Below Python 3.12 it also gives foodscan.kcal_fallback the 3.12 float sum (amendment A4: install_sum_shim)."""
    from eval import cropname_core as CC
    from foodscan import kcal_fallback as KF
    path = Path(cache) if cache else ALL_CACHE
    if not path.exists():
        raise FileNotFoundError(f"kcal fallback cache {path} not found (python3 -I pipeline/eval/namer2_price.py merge-caches builds {ALL_CACHE})")
    if force or _STATE.get("cache") != str(path):
        KF.reset()
    CC.setup_pricing(path, endpoint=False)
    os.environ.pop("OPENAI_BASE_URL", None)
    _STATE.update(cache=str(path), shipped_cache_present=bool(KF.SHIPPED_CACHE.exists()), sum_shim=install_sum_shim(KF))
    return dict(_STATE)


def _ensure() -> None:
    """Re-apply the pricing environment before every pricing call (cheap, idempotent): the settings and the cache last chosen by setup_pricing (default ALL_CACHE), whatever the process environment says
    now (an OPENAI_BASE_URL set meanwhile is removed again)."""
    setup_pricing(_STATE.get("cache"))


def merge_caches(paths, out=None) -> dict:
    """Union of kcal fallback caches ({"prompt_version", "entries": {key: {"raw": answer}}}; key = model|prompt version|normalised name[|repair]).  A key present in several caches must carry the same
    answer: differing answers are returned under `conflicts` (the first file's answer is kept, the caller decides).  Written to `out` in the pipeline's own format when given."""
    entries, owner, count, conflicts, versions, per = {}, {}, {}, [], set(), {}
    for p in paths:
        d = json.loads(Path(p).read_text())
        versions.add(d.get("prompt_version"))
        per[str(p)] = len(d.get("entries", {}))
        for k, v in d.get("entries", {}).items():
            count[k] = count.get(k, 0) + 1
            if k in entries:
                if entries[k]["raw"] != v["raw"]:
                    conflicts.append({"key": k, "kept_from": owner[k], "other": str(p)})
                continue
            entries[k], owner[k] = {"raw": v["raw"]}, str(p)
    if len(versions) > 1:
        raise ValueError(f"caches of different prompt versions cannot be merged: {sorted(map(str, versions))}")
    rep = {"inputs": per, "n_entries": len(entries), "prompt_version": next(iter(versions), None), "conflicts": conflicts, "keys_in_several_inputs": sum(1 for c in count.values() if c > 1)}
    if out is not None:
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(out.suffix + ".tmp")
        tmp.write_text(json.dumps({"prompt_version": rep["prompt_version"], "entries": dict(sorted(entries.items()))}, indent=1, sort_keys=True))
        tmp.replace(out)
    return rep


@contextlib.contextmanager
def _cache_only(misses: list):
    """Inside the block every kcal_fallback.ask() reads the cache and is handed a chat function that refuses (so even a set OPENAI_BASE_URL cannot lead to a call); an ask() without an answer is
    appended to `misses` as (name, variant)."""
    from foodscan import kcal_fallback as KF
    orig = KF.ask

    def refuse(messages, model):
        raise RuntimeError("namer2_price: an LLM call is not allowed in cache-only pricing")

    def spy(name, chat=None, model=None, variant="", messages=None):
        out = orig(name, refuse, model, variant, messages)
        if out[0] is None:
            misses.append((name, variant))
        return out

    KF.ask = spy
    try:
        yield
    finally:
        KF.ask = orig


# ------------------------------------------------------------------------------------------------------------------------------ one row under one name
def is_carve(row: dict, rel: float = TOL_CARVE) -> bool:
    """True when the row is on the carve path: its stored mass volume equals the pipeline's carved_mass_volume of its pipeline volume for its own kind (relative `rel`).  A row without volumes is not."""
    vol, mv = _f(row.get("pred_volume_ml")), _f(row.get("mass_volume_ml"))
    if vol is None or mv is None:
        return False
    cm = float(_carved_fn()(vol, row.get("pred_kind") or ""))
    return abs(mv - cm) <= rel * max(abs(mv), abs(cm))


def price_item(row: dict, name: str, missing: set | None = None) -> dict:
    """`row` re-priced under `name` by foodscan.main._price.  -> {kcal (None: no mass, or the name needs the fallback), mass_g, kind, kind_changed (against the row's pred_kind), carve, mass_volume_ml,
    provenance, needs_fallback, misses, nutrition_source}.  A row without a predicted item cannot be re-priced (ValueError)."""
    from foodscan import main as M
    from foodscan.density_table import infer_kind
    _ensure()
    if not has_item(row):
        raise ValueError(f"row has no predicted item (scene {row.get('scene')}, gid {row.get('gid')}, role {row.get('role')})")
    name = str(name)
    env, vol, mv0 = _f(row["volume_envelope_ml"]), _f(row.get("pred_volume_ml")), _f(row.get("mass_volume_ml"))
    carve = is_carve(row)
    kind = infer_kind(name, None)[0]
    mv = float(_carved_fn()(vol, kind)) if carve else (mv0 if mv0 is not None else env)
    it = {"name": name, "volume_envelope_ml": env, "mass_volume_ml": mv, "footprint_cm2": _f(row.get("footprint_cm2")), "height_mm": _f(row.get("height_mm")), "warnings": []}
    misses: list = []
    with _cache_only(misses):
        M._price(it)
    needs = bool(misses)
    if needs and missing is not None:
        missing.add(name)
    return {"kcal": None if needs else it.get("kcal"), "mass_g": it.get("mass_g"), "kind": it.get("kind"), "kind_changed": it.get("kind") != row.get("pred_kind"), "carve": carve, "mass_volume_ml": mv,
            "provenance": "needs_fallback" if needs else (it.get("nutrition_provenance") or {}).get("kind"), "needs_fallback": needs, "misses": misses,
            "nutrition_source": it.get("nutrition_source")}


def price_row(row: dict, name: str, missing: set | None = None) -> float | None:
    """The kcal of the collector row (scored, fragment or extra) re-priced under `name`; None when the name is neither in the table nor in the cache (it is added to `missing` when a set is given) and when
    the pipeline gives the item no mass (a detection failure: envelope volume <= 0)."""
    return price_item(row, name, missing)["kcal"]


def true_name_kcal(row: dict, missing: set | None = None) -> float | None:
    """O2: the row priced under its TRUE name on its own instance and volume (the oracle of docs/NAMER2.md 0.4; a diagnostic, never a selectable arm)."""
    return price_row(row, row["true_name"], missing)


def needs_fallback(name: str) -> bool:
    """True when pricing `name` would need the LLM ingredient breakdown and the cache has no answer for it (the names to hand to the cluster's fallback job)."""
    row = {"pred_item": 0, "volume_envelope_ml": 100.0, "pred_volume_ml": 100.0, "mass_volume_ml": 100.0, "pred_kind": "", "footprint_cm2": 30.0, "height_mm": 20.0}
    return price_item(row, name)["needs_fallback"]


# ------------------------------------------------------------------------------------------------------------------------------ the tables of one set
@dataclass
class SetTables:
    """The collector tables of one set (arm FROZEN1 and the ORN_T2 rows) and the published scorer output; every row is the CSV dict (strings), the HOLD flag is `row["hold"]` (0 / 1)."""
    name: str
    scored: dict        # (scene, gid) -> scored row
    fragments: dict     # (scene, gid) -> [fragment rows]  (the fragments absorbed by that scored row)
    extras: dict        # scene -> [extra rows]
    scenes: dict        # scene -> kcal_scenes row (kcal_pop, tot_k_ape, ...)
    orn: dict           # (scene, gid) -> ORN_T2 scored row
    pub_items: dict     # (scene, gid) -> published rows_items.csv row of arm FROZEN1
    pub_scenes: dict    # scene -> published rows_scenes.csv row of arm FROZEN1
    summary: dict       # published summary.json
    paths: dict
    gids: dict          # scene -> sorted gids of its scored rows


def load_set(name: str, collect_dir=None, published_dir=None, hold=None) -> SetTables:
    """The tables of `name` in (val, dev, sealed): FROZEN1 scored rows keyed (scene, gid), fragments and extras, the per-plate kcal_scenes rows (kcal_pop), the ORN_T2 scored rows, the published rows_items.csv /
    rows_scenes.csv / summary.json.  `hold` = the HOLD family names (default results/frozen2/hold_families.txt; sealed set only, as namer2_data.fit_rows)."""
    if name not in K.SETS:
        raise ValueError(f"unknown set {name!r} (val, dev, sealed)")
    kin = (Path(collect_dir) / "kcal_inputs.csv") if collect_dir else Path(D.KCAL_TABLES[name])
    ksc = kin.with_name("kcal_scenes.csv")
    pub = Path(published_dir or PUBLISHED[name])
    paths = {"kcal_inputs": kin, "kcal_scenes": ksc, "rows_items": pub / "rows_items.csv", "rows_scenes": pub / "rows_scenes.csv", "summary": pub / "summary.json"}
    absent = [str(p) for p in paths.values() if not p.exists()]
    if absent:
        raise FileNotFoundError(f"set {name}: tables not found: {absent}")
    holds = D.hold_families() if hold is None else set(hold)
    scored, frags, extras, orn, gids = {}, {}, {}, {}, {}
    with open(kin, newline="") as fh:
        for r in csv.DictReader(fh):
            if r["arm"] not in ("FROZEN1", "ORN_T2"):
                continue
            r["hold"] = int(name == "sealed" and (r.get("family") or "") in holds)
            if r["arm"] == "ORN_T2":
                if r["role"] == "scored":
                    orn[(r["scene"], int(r["gid"]))] = r
                continue
            if r["role"] == "scored":
                scored[(r["scene"], int(r["gid"]))] = r
            elif r["role"] == "fragment":
                frags.setdefault((r["scene"], int(r["gid"])), []).append(r)
            elif r["role"] == "extra":
                extras.setdefault(r["scene"], []).append(r)
    for (sc, g) in scored:
        gids.setdefault(sc, []).append(g)
    for sc in gids:
        gids[sc].sort()
    scenes = {r["scene"]: r for r in csv.DictReader(open(ksc, newline="")) if r["arm"] == "FROZEN1"}
    pub_items = {(r["scene"], int(r["gid"])): r for r in csv.DictReader(open(paths["rows_items"], newline="")) if r["arm"] == "FROZEN1"}
    pub_scenes = {r["scene"]: r for r in csv.DictReader(open(paths["rows_scenes"], newline="")) if r["arm"] == "FROZEN1"}
    return SetTables(name, scored, frags, extras, scenes, orn, pub_items, pub_scenes, json.loads(paths["summary"].read_text()), paths, gids)


# ------------------------------------------------------------------------------------------------------------------------------ the per-plate value
def _true_of(r: dict) -> dict:
    v, m, k = _f(r.get("true_volume_ml")), _f(r.get("true_mass_g")), _f(r.get("true_kcal"))
    return {"v": v, "m": float(m) if m else None, "k": k, "name": r.get("true_name")}      # as eval.kcal_e2e_plated.gt_rows


def _pred_of(r: dict, kcal) -> dict:
    from eval import kcal_e2e_plated as KP
    return KP._pred({"volume_ml": _f(r.get("pred_volume_ml")), "mass_g": _f(r.get("pred_mass_g")), "kcal": kcal})


def plate_records(tables: SetTables, kcal_by_row: dict | None = None, hold: str = "keep") -> dict:
    """{scene: scorer record} of every kcal-population plate in the format of eval.kcal_e2e_plated.scene_record.  kcal_by_row maps (scene, gid) to the new kcal of a scored row (an absent key keeps
    the row's kcal; None = the item has no kcal and counts 0, as the scorer does); fragments and extras keep theirs.  hold: keep = every row; drop = without the HOLD scored rows and their fragments, extras kept
    (the FIT value, docs/NAMER2.md 0.2); only = the HOLD scored rows and their fragments only, no extras (the HOLD value).  A plate left without a scored row has no record."""
    if hold not in HOLDS:
        raise ValueError(f"hold must be one of {HOLDS}, not {hold!r}")
    new = kcal_by_row or {}
    for key in new:
        r = tables.scored.get(tuple(key))
        if r is None or str(r.get("found")) not in ("1", "1.0", "True"):
            raise ValueError(f"kcal_by_row key {key!r} is not a found scored row of set {tables.name} (a missed GT item has no predicted item to rename)")
    recs = {}
    for sc in sorted(tables.gids):
        srow = tables.scenes.get(sc)
        if srow is None or not int(float(srow["kcal_pop"] or 0)):
            continue
        rows = []
        for g in tables.gids[sc]:
            r = tables.scored[(sc, g)]
            if (hold == "drop" and r["hold"]) or (hold == "only" and not r["hold"]):
                continue
            pred = None
            if str(r.get("found")) in ("1", "1.0", "True"):
                pred = _pred_of(r, new[(sc, g)] if (sc, g) in new else _f(r.get("pred_kcal")))
            frags = [_pred_of(f, _f(f.get("pred_kcal"))) for f in tables.fragments.get((sc, g), [])]
            rows.append({"gid": g, "true": _true_of(r), "pred": pred, "frags": frags})
        if not rows:
            continue
        extras = [] if hold == "only" else [_pred_of(e, _f(e.get("pred_kcal"))) for e in tables.extras.get(sc, [])]
        recs[sc] = {"scene": sc, "container": None, "pilot": False, "failed": False, "kcal_ok": bool(int(float(srow["kcal_ok"]))), "rows": rows, "extras": extras}
    return recs


def plate_values(tables: SetTables, kcal_by_row: dict | None = None, hold: str = "keep", signed: bool = False) -> dict:
    """{scene: per-plate calorie APE (percent)} of every kcal-population plate, from the scorer's own eval.kcal_e2e_plated.arm_values on the records of plate_records (signed=True: the signed error)."""
    from eval import kcal_e2e_plated as KP
    recs = plate_records(tables, kcal_by_row, hold)
    av = KP.arm_values(recs, "")
    vals = av["tot_sgn"] if signed else av["tot_ape"]
    return {sc: float(v) for sc, v in zip(av["scenes_k"], vals)}


def published_plate_values(tables: SetTables) -> dict:
    """{scene: published tot_k_ape} of the kcal-population plates of arm FROZEN1 (rows_scenes.csv; a plate without a value is left out)."""
    out = {}
    for sc, r in tables.pub_scenes.items():
        if int(float(r["kcal_pop"] or 0)) and _f(r.get("tot_k_ape")) is not None:
            out[sc] = float(r["tot_k_ape"])
    return out


def median_ci(values: dict, B: int = 10000) -> tuple[float, float, float]:
    """(median, 2.5 %, 97.5 %) of the plate values: the scorer's own frozen_score.boot1 (scene-clustered percentile bootstrap, default_rng(0), each plate its own cluster)."""
    import numpy as np
    from eval import frozen_score as FS
    sc = sorted(values)
    return FS.boot1(np.array([values[s] for s in sc], float), np.array(sc, object), np.median, B)


# ------------------------------------------------------------------------------------------------------------------------------ identity checks (docs/NAMER2.md 0.7)
def _status(ok: bool) -> str:
    return "PASS" if ok else "FAIL"


def check_a(t: SetTables) -> dict:
    """(a) match_level(pred_name, true_name) exact / price of every FROZEN1 scored row against the published rows_items.csv."""
    from eval import cropname_core as CC
    _ensure()                                                       # matching level L1b for the price key
    bad, n_found = [], 0
    for key, r in t.scored.items():
        found = str(r.get("found")) in ("1", "1.0")
        n_found += found
        lv = CC.match_level(r.get("pred_name") or None, r["true_name"]) if found else {"exact": False, "price": False}
        p = t.pub_items.get(key)
        if p is None:
            continue
        mine = (int(lv["exact"]), int(lv["price"]))
        pub = (int(float(p["exact"])), int(float(p["price"])))
        if mine != pub:
            bad.append({"scene": key[0], "gid": key[1], "pred_name": r.get("pred_name"), "true_name": r["true_name"], "mine_exact_price": list(mine), "published_exact_price": list(pub)})
    only_mine = sorted(set(t.scored) - set(t.pub_items))
    only_pub = sorted(set(t.pub_items) - set(t.scored))
    return {"status": _status(not bad and not only_mine and not only_pub), "rows": len(t.scored), "found_rows": n_found, "mismatches": len(bad), "rows_only_in_collector": len(only_mine),
            "rows_only_in_published": len(only_pub), "failing": bad}


def check_b(t: SetTables, B: int | None = None) -> dict:
    """(b) the full-plate value of every kcal-population plate against the published tot_k_ape (1e-9) and the median with its interval against summary.json absolute.FROZEN1.per_plate_kcal_ape.
    Also (docs/NAMER2.md 0.2): the FIT value (hold='drop') of a plate without a HOLD row IS the published value; the plates with FIT rows / with HOLD rows are counted."""
    B = int(B or t.summary.get("B") or 10000)
    mine, pub = plate_values(t, None, "keep"), published_plate_values(t)
    only_mine, only_pub = sorted(set(mine) - set(pub)), sorted(set(pub) - set(mine))
    diffs = {sc: abs(mine[sc] - pub[sc]) for sc in set(mine) & set(pub)}
    bad = sorted((sc for sc, d in diffs.items() if d > TOL_PLATE), key=lambda s: -diffs[s])
    ref = t.summary["absolute"]["FROZEN1"]["per_plate_kcal_ape"]
    m_mine, m_pub = median_ci(mine, B), median_ci(pub, B)
    d_ref = [abs(a - b) for a, b in zip(m_mine, ref)]
    fit, hold_only = plate_values(t, None, "drop"), plate_values(t, None, "only")
    no_hold = [sc for sc in mine if not any(t.scored[(sc, g)]["hold"] for g in t.gids[sc])]
    fit_bad = [sc for sc in no_hold if sc not in fit or sc not in pub or abs(fit[sc] - pub[sc]) > TOL_PLATE]
    ok = not only_mine and not only_pub and not bad and max(d_ref) <= TOL_PLATE and len(mine) > 0 and not fit_bad
    return {"status": _status(ok), "plates": len(mine), "plates_published": len(pub), "plates_only_in_collector": only_mine,
            "plates_only_in_published": only_pub, "plates_over_tolerance": len(bad), "max_abs_plate_diff": max(diffs.values()) if diffs else None,
            "worst_plates": [{"scene": sc, "mine": mine[sc], "published": pub[sc]} for sc in bad[:10]], "B": B,
            "median_ci_mine": list(m_mine), "median_ci_published_rows": list(m_pub), "median_ci_summary_json": list(ref), "max_abs_diff_to_summary": max(d_ref),
            "plates_without_hold_row": len(no_hold), "fit_value_differs_from_published_on_those": len(fit_bad), "plates_with_fit_rows": len(fit), "plates_with_hold_rows": len(hold_only)}


def _kind_of_provenance(r: dict) -> str:
    return "fallback" if r.get("nutrition_provenance") == "llm_ingredients" else "table"


def check_c(t: SetTables, missing: set) -> dict:
    """(c) price_row(row, own pred_name) = pred_kcal of every FROZEN1 scored, fragment and extra row that has one: relative difference < 1e-9 for a row priced from a table row (or the generic median),
    relative difference < 1e-12 for a row priced from the cached fallback (amendment A1 of docs/NAMER2.md; the rule was "equal" before it: the mass-weighted mean of kcal_fallback uses the builtin sum(),
    which is compensated from Python 3.12 on, so an interpreter older than the cluster's 3.12 can differ from the stored value by one unit in the last place).  Rows without a pred_kcal are counted: the
    re-price must not give them one either (information, not a gate).  A fallback row that passes only through A1 (not bit-equal) is listed in `a1_tolerated`; `status_strict_equality` is the status the
    pre-A1 rule would give; `status_if_ulp_only_tolerated` is kept for the stored format (with A1 it equals `status`)."""
    rows = [("scored", r) for r in t.scored.values() if str(r.get("found")) in ("1", "1.0")] + [("fragment", f) for fs in t.fragments.values() for f in fs] + [("extra", e) for es in t.extras.values() for e in es]
    n = {"scored": 0, "fragment": 0, "extra": 0}
    via = {"table": 0, "fallback": 0}
    fail, tolerated, nokcal, nokcal_incons, carve_n, fb_exact = [], [], 0, 0, {"carve": 0, "plane": 0}, 0
    for role, r in rows:
        res = price_item(r, r["pred_name"], missing)
        carve_n["carve" if res["carve"] else "plane"] += 1
        want = _f(r.get("pred_kcal"))
        if want is None:
            nokcal += 1
            nokcal_incons += int(res["kcal"] is not None)
            continue
        n[role] += 1
        how = _kind_of_provenance(r)
        via[how] += 1
        got = res["kcal"]
        fb_exact += int(how == "fallback" and got == want)
        ok = got is not None and _rel(got, want) < (TOL_FALLBACK if how == "fallback" else TOL_PRICE)      # amendment A1: fallback rows at relative 1e-12 (was equality)
        if ok and how == "fallback" and got != want:
            tolerated.append({"scene": r["scene"], "gid": r["gid"], "role": role, "pred_name": r["pred_name"], "pred_kcal": want, "repriced": got, "rel_diff": _rel(got, want)})
        if not ok:
            rel = _rel(got, want) if got is not None else None
            fail.append({"scene": r["scene"], "gid": r["gid"], "role": role, "pred_name": r["pred_name"], "pred_kcal": want, "repriced": got, "provenance": r.get("nutrition_provenance"), "price_provenance": res["provenance"],
                         "rel_diff": rel, "ulp_only": bool(how == "fallback" and rel is not None and rel < TOL_ULP), "pred_kind": r.get("pred_kind"), "price_kind": res["kind"], "carve": res["carve"]})
    ulp = sum(1 for x in fail if x["ulp_only"])
    return {"status": _status(not fail), "status_strict_equality": _status(not fail and not tolerated), "status_if_ulp_only_tolerated": _status(len(fail) == ulp), "rows_checked": n,
            "rows_priced_from_table": via["table"], "rows_priced_from_fallback": via["fallback"], "fallback_rows_exactly_equal": fb_exact, "fallback_rows_a1_tolerated": len(tolerated),
            "failing_rows": len(fail), "failing_ulp_only_rows": ulp, "rows_without_pred_kcal": nokcal, "rows_without_pred_kcal_but_priced": nokcal_incons,
            "carve_plane": carve_n, "python": sys.version.split()[0], "a1_tolerated": tolerated, "failing": fail}


def oracle_report(t: SetTables, missing: set) -> dict:
    """(d) O2: price_row(row, true_name) of every FROZEN1 scored row against the ORN_T2 row of the same (scene, gid) whose pred_volume_ml equals the FROZEN1 row's: how many rows are comparable and how
    many agree to 1e-6 relative.  A REPORT, not a gate (ORN_T2 re-runs SAM with the oracle names; some masks differ)."""
    from eval import cropname_core as CC
    cnt = {"frozen1_found_rows": 0, "orn_t2_pair_found": 0, "volume_differs": 0, "orn_has_no_kcal": 0, "comparable": 0, "needs_fallback": 0, "agree": 0, "disagree": 0}
    dis = []
    agree_kind_changed = disagree_kind_changed = 0
    for key, r in t.scored.items():
        if str(r.get("found")) not in ("1", "1.0") or not has_item(r):
            continue
        cnt["frozen1_found_rows"] += 1
        o = t.orn.get(key)
        if o is None or str(o.get("found")) not in ("1", "1.0") or _f(o.get("pred_volume_ml")) is None:
            continue
        cnt["orn_t2_pair_found"] += 1
        v1, v2 = _f(r["pred_volume_ml"]), _f(o["pred_volume_ml"])
        if v1 is None or _rel(v1, v2) > TOL_VOLUME:
            cnt["volume_differs"] += 1
            continue
        if _f(o.get("pred_kcal")) is None:
            cnt["orn_has_no_kcal"] += 1
            continue
        res = price_item(r, r["true_name"], missing)
        if res["needs_fallback"]:
            cnt["needs_fallback"] += 1
            continue
        cnt["comparable"] += 1
        want, got = float(o["pred_kcal"]), res["kcal"]
        changed = res["kind"] != r.get("pred_kind")
        if got is not None and _rel(got, want) <= TOL_O2:
            cnt["agree"] += 1
            agree_kind_changed += int(changed)
        else:
            cnt["disagree"] += 1
            disagree_kind_changed += int(changed)
            alt = price_item(r, o["pred_name"], missing) if o.get("pred_name") else None          # the same row priced under the name ORN_T2 itself gave the item
            under_orn = alt is not None and alt["kcal"] is not None and _rel(alt["kcal"], want) <= TOL_O2
            dis.append({"scene": key[0], "gid": key[1], "true_name": r["true_name"], "frozen1_pred_name": r.get("pred_name"), "orn_pred_name": o.get("pred_name"), "orn_kcal": want, "o2_kcal": got,
                        "rel_diff": (_rel(got, want) if got is not None else None), "agrees_when_priced_under_the_orn_name": bool(under_orn), "orn_name_is_true_name": CC.norm_name(o.get("pred_name") or "") == CC.norm_name(r["true_name"]),
                        "orn_kind": o.get("pred_kind"), "o2_kind": res["kind"], "frozen1_kind": r.get("pred_kind"), "carve": res["carve"], "orn_mass_volume_ml": _f(o.get("mass_volume_ml")), "o2_mass_volume_ml": res["mass_volume_ml"]})
    cnt["agree_rows_where_the_kind_changes"] = agree_kind_changed
    cnt["disagree_rows_where_the_kind_changes"] = disagree_kind_changed
    cnt["disagree_with_orn_name_not_the_true_name"] = sum(1 for d in dis if not d["orn_name_is_true_name"])
    cnt["disagree_with_orn_name_equal_to_the_true_name"] = sum(1 for d in dis if d["orn_name_is_true_name"])
    cnt["disagree_but_agree_when_priced_under_the_orn_name"] = sum(1 for d in dis if d["agrees_when_priced_under_the_orn_name"])
    return {"status": "REPORT", **cnt, "agree_share_of_comparable": (cnt["agree"] / cnt["comparable"]) if cnt["comparable"] else None, "disagreeing": dis}


def carve_plane_report(t: SetTables) -> dict:
    """The carve / plane rule on every FROZEN1 row with a predicted item: the decision by the mass-volume equality against the carve flag of the published rows_scenes.csv (`carve_used` of the run, a
    per-scene flag; absent in older scorer files), and the plane rows' mass volume against their envelope.  Rows with envelope volume <= 0 get no mass (detection failures) and are counted apart."""
    rows = [r for r in t.scored.values() if str(r.get("found")) in ("1", "1.0")] + [f for fs in t.fragments.values() for f in fs] + [e for es in t.extras.values() for e in es]
    out = {"rows_with_item": 0, "no_mass_rows": 0, "carve": 0, "plane": 0, "plane_mass_volume_equals_envelope": 0, "flag_available": 0, "agree_with_scene_flag": 0, "carve_in_scene_flag_false": 0,
           "plane_in_scene_flag_true": 0}
    odd = []
    for r in rows:
        if not has_item(r):
            continue
        out["rows_with_item"] += 1
        if _f(r["volume_envelope_ml"]) <= 0:
            out["no_mass_rows"] += 1
            continue
        carve = is_carve(r)
        out["carve" if carve else "plane"] += 1
        if not carve:
            mv, env = _f(r.get("mass_volume_ml")), _f(r["volume_envelope_ml"])
            out["plane_mass_volume_equals_envelope"] += int(mv is not None and _rel(mv, env) <= 1e-9)
        flag = (t.pub_scenes.get(r["scene"]) or {}).get("carve_used")
        if flag in ("True", "False"):
            out["flag_available"] += 1
            agree = (flag == "True") == carve
            out["agree_with_scene_flag"] += int(agree)
            if not agree:
                out["carve_in_scene_flag_false" if carve else "plane_in_scene_flag_true"] += 1
                odd.append({"scene": r["scene"], "gid": r["gid"], "role": r["role"], "pred_kind": r.get("pred_kind"), "pred_volume_ml": r["pred_volume_ml"], "mass_volume_ml": r["mass_volume_ml"],
                            "volume_envelope_ml": r["volume_envelope_ml"], "scene_carve_used": flag})
    priced = out["carve"] + out["plane"]
    out["decision_share_carve"] = out["carve"] / priced if priced else None
    out["hit_rate_vs_scene_flag"] = (out["agree_with_scene_flag"] / out["flag_available"]) if out["flag_available"] else None
    out["disagreeing"] = odd
    return out


def _sha(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def identity(name: str, cache=None, B: int | None = None, collect_dir=None, published_dir=None) -> dict:
    """All identity checks of docs/NAMER2.md 0.7 on one set.  `status` = FAIL when (a), (b) or (c) fails."""
    state = setup_pricing(cache)
    from foodscan import kcal_fallback as KF
    t = load_set(name, collect_dir, published_dir)
    missing: set = set()
    res = {"set": name, "tables": {k: {"path": str(v), "sha256_16": _sha(v)} for k, v in t.paths.items()}, "settings": {"matching": "L1b", "kcal_fallback": "auto, cache only", "naming_model": os.environ.get("NAMING_MODEL"),
           "cache": state["cache"], "cache_sha256_16": _sha(state["cache"]), "cache_entries": len(json.loads(Path(state["cache"]).read_text()).get("entries", {})), "shipped_seed_cache_present": state["shipped_cache_present"],
           "sum_shim_a4": bool(state.get("sum_shim")), "python": sys.version.split()[0],
           "openai_base_url_set": bool(os.environ.get("OPENAI_BASE_URL")), "endpoint_configured": bool(KF.endpoint_configured())},
           "counts": {"scored_rows": len(t.scored), "scored_found": sum(1 for r in t.scored.values() if str(r.get("found")) in ("1", "1.0")), "fragments": sum(len(v) for v in t.fragments.values()),
                      "extras": sum(len(v) for v in t.extras.values()), "plates": len(t.scenes), "kcal_pop_plates": sum(1 for r in t.scenes.values() if int(float(r["kcal_pop"] or 0))),
                      "hold_scored_rows": sum(int(r["hold"]) for r in t.scored.values())}}
    res["a"], res["b"] = check_a(t), check_b(t, B)
    res["c"] = check_c(t, missing)
    res["d"] = oracle_report(t, missing)
    res["carve_plane"] = carve_plane_report(t)
    res["missing_names"] = sorted(missing)
    res["missing_cache_keys"] = sorted({KF.norm_name(n) for n in missing})
    res["status"] = _status(all(res[k]["status"] == "PASS" for k in "abc"))
    return res


def _ci(x) -> str:
    return "n/a" if x is None else f"{x[0]:.6f} [{x[1]:.6f}, {x[2]:.6f}]"


def to_md(res: dict) -> str:
    if res.get("error"):
        return f"# NAMER2 identity checks: set {res['set']}\n\n**FAIL**: {res['error']}\n"
    a, b, c, d, cp = res["a"], res["b"], res["c"], res["d"], res["carve_plane"]
    L = [f"# NAMER2 identity checks: set {res['set']} (docs/NAMER2.md 0.7)", "",
         f"Overall: **{res['status']}**.  Made by `pipeline/eval/namer2_price.py identity` (Python {c['python']}) from the collector tables and the published scorer output of the set; FROZEN1 (T2), L1b, kcal fallback in cache-only mode.", "",
         "| check | what | result | counts |", "|---|---|---|---|",
         f"| (a) | exact and price of re-matched pred_name = rows_items.csv | **{a['status']}** | {a['rows']} scored rows ({a['found_rows']} found), {a['mismatches']} mismatches, {a['rows_only_in_collector']} only in the collector table, {a['rows_only_in_published']} only in the published file |",
         f"| (b) | full-plate value = published tot_k_ape (1e-9); median and 95 % interval = summary.json | **{b['status']}** | {b['plates']} kcal-population plates ({b['plates_published']} published), "
         f"{b['plates_over_tolerance']} over tolerance, max |diff| {b['max_abs_plate_diff']}; max |diff| of median and interval to summary.json {b['max_abs_diff_to_summary']:.3g}; "
         f"FIT value of the {b['plates_without_hold_row']} plates without a HOLD row differs from the published value on {b['fit_value_differs_from_published_on_those']} |",
         f"| (c) | price_row(row, own pred_name) = pred_kcal | **{c['status']}** | {sum(c['rows_checked'].values())} rows with a pred_kcal (scored {c['rows_checked']['scored']}, "
         f"fragment {c['rows_checked']['fragment']}, extra {c['rows_checked']['extra']}): {c['rows_priced_from_table']} from a table row, {c['rows_priced_from_fallback']} from the cached fallback "
         f"({c['fallback_rows_exactly_equal']} of them equal to the last digit, {c.get('fallback_rows_a1_tolerated', 0)} differ in the last digit and pass at relative 1e-12: amendment A1); {c['failing_rows']} failing; "
         f"{c['rows_without_pred_kcal']} rows without a pred_kcal ({c['rows_without_pred_kcal_but_priced']} of them priced by the re-price) |",
         f"| (d) | O2 against ORN_T2 (report) | REPORT | {d['comparable']} comparable of {d['frozen1_found_rows']} found FROZEN1 rows ({d['orn_t2_pair_found']} have a found ORN_T2 row, {d['volume_differs']} of those with a different volume); {d['agree']} agree to 1e-6, {d['disagree']} disagree, {d['needs_fallback']} need the fallback |", "",
         "## (a)", "", f"{a['mismatches']} of {a['rows']} rows differ.", ""]
    for x in a["failing"][:50]:
        L.append(f"* {x['scene']} gid {x['gid']}: pred `{x['pred_name']}`, true `{x['true_name']}`, mine (exact, price) {x['mine_exact_price']}, published {x['published_exact_price']}")
    L += ["", "## (b)", "", f"Plates {b['plates']}; B = {b['B']}; plates with FIT rows {b['plates_with_fit_rows']}, with HOLD rows {b['plates_with_hold_rows']}.", "",
          f"* median [95 % interval] from the collector rows through the scorer's functions: {_ci(b['median_ci_mine'])}",
          f"* the same from the published tot_k_ape: {_ci(b['median_ci_published_rows'])}",
          f"* summary.json absolute.FROZEN1.per_plate_kcal_ape: {_ci(b['median_ci_summary_json'])}", ""]
    for x in b["worst_plates"]:
        L.append(f"* over tolerance: {x['scene']} mine {x['mine']} published {x['published']}")
    if b["plates_only_in_collector"] or b["plates_only_in_published"]:
        L.append(f"* plates only in the collector table {b['plates_only_in_collector']}; only in the published file {b['plates_only_in_published']}")
    L += ["", "## (c)", "", f"{c['failing_rows']} failing rows of {sum(c['rows_checked'].values())}.  Rows priced from a table row: relative difference < 1e-9; rows priced from the cached fallback: relative difference < 1e-12 "
          "(amendment A1 of docs/NAMER2.md; the rule as first written was equality).", ""]
    for x in c["failing"][:60]:
        L.append(f"* {x['scene']} gid {x['gid']} {x['role']}: `{x['pred_name']}` pred_kcal {x['pred_kcal']!r} re-priced {x['repriced']!r} (relative difference {x['rel_diff']}; stored provenance {x['provenance']}, re-price {x['price_provenance']}, kind {x['pred_kind']} -> {x['price_kind']}, carve {x['carve']})")
    if c.get("a1_tolerated"):
        L += ["", f"{len(c['a1_tolerated'])} rows priced from the cached fallback differ from the stored value in the last digit and pass under amendment A1 (relative difference below 1e-12):", ""]
        for x in c["a1_tolerated"][:20]:
            L.append(f"* {x['scene']} gid {x['gid']} {x['role']}: `{x['pred_name']}` pred_kcal {x['pred_kcal']!r} re-priced {x['repriced']!r} (relative difference {x['rel_diff']:.3g})")
        L += ["", "The mass-weighted mean of the ingredient table values in `foodscan.kcal_fallback` is computed with the builtin `sum()`, which sums floats with compensation from Python 3.12 on; "
                  f"the collector ran in the cluster's Python 3.12, this check ran in Python {c['python']}.  Status under the rule as first written (equality): **{c.get('status_strict_equality', 'n/a')}**."]
    L += ["", "## (d) O2 = price_row(row, true_name) against ORN_T2 (rows with an equal pred_volume_ml)", "",
          f"* FROZEN1 found rows {d['frozen1_found_rows']}; with a found ORN_T2 row {d['orn_t2_pair_found']}; different volume (masks differ) {d['volume_differs']}; ORN_T2 row without kcal {d['orn_has_no_kcal']}; true name needs the fallback {d['needs_fallback']}",
          f"* comparable {d['comparable']}; agree to 1e-6 relative {d['agree']} ({d['agree_share_of_comparable'] if d['agree_share_of_comparable'] is None else format(d['agree_share_of_comparable'], '.4f')}); disagree {d['disagree']}",
          f"* of the disagreeing rows: ORN_T2's own name is not the true name {d['disagree_with_orn_name_not_the_true_name']}, equal to the true name {d['disagree_with_orn_name_equal_to_the_true_name']}; rows where the kind changes between FROZEN1's name and the true name: agree {d['agree_rows_where_the_kind_changes']}, disagree {d['disagree_rows_where_the_kind_changes']}",
          f"* of the disagreeing rows, priced under the name ORN_T2 itself gave the item they reproduce its kcal: {d['disagree_but_agree_when_priced_under_the_orn_name']} of {d['disagree']}", ""]
    for x in d["disagreeing"][:40]:
        L.append(f"* {x['scene']} gid {x['gid']}: true `{x['true_name']}`, FROZEN1 `{x['frozen1_pred_name']}`, ORN_T2 `{x['orn_pred_name']}`; ORN_T2 kcal {x['orn_kcal']:.6g}, O2 {x['o2_kcal']}, reproduced under the ORN name {x['agrees_when_priced_under_the_orn_name']}; kinds F1 {x['frozen1_kind']} / ORN {x['orn_kind']} / O2 {x['o2_kind']}; carve {x['carve']}")
    L += ["", "## Carve / plane rule", "",
          f"* rows with a predicted item {cp['rows_with_item']}, of them without a mass (envelope volume <= 0) {cp['no_mass_rows']}; decided carve {cp['carve']}, plane {cp['plane']}; plane rows whose mass volume equals their envelope {cp['plane_mass_volume_equals_envelope']}",
          "* against the carve flag of the published rows_scenes.csv: " + (f"{cp['agree_with_scene_flag']} of {cp['flag_available']} rows agree ({cp['hit_rate_vs_scene_flag']:.4f}); carve decided in a scene without carving {cp['carve_in_scene_flag_false']}, plane decided in a carved scene {cp['plane_in_scene_flag_true']}" if cp['flag_available'] else "the published file has no carve_used column (older scorer file): not available"), ""]
    for x in cp["disagreeing"][:20]:
        L.append(f"* {x['scene']} gid {x['gid']} {x['role']} kind {x['pred_kind']}: volume {x['pred_volume_ml']}, mass volume {x['mass_volume_ml']}, envelope {x['volume_envelope_ml']}, scene carve_used {x['scene_carve_used']}")
    s = res["settings"]
    L += ["", "## Names without a table row and without a cached answer (need the cluster fallback job)", "",
          (", ".join(f"`{n}`" for n in res["missing_names"]) if res["missing_names"] else "none"), "",
          "## Settings and inputs", "",
          f"* matching {s['matching']}; fallback {s['kcal_fallback']}; NAMING_MODEL `{s['naming_model']}`; cache `{s['cache']}` ({s['cache_entries']} entries, sha256 {s['cache_sha256_16']}); shipped seed cache present {s['shipped_seed_cache_present']}; OPENAI_BASE_URL set {s['openai_base_url_set']}",
          f"* CPython {s.get('python', c['python'])}; `foodscan.kcal_fallback.sum` = the CPython 3.12 float sum of `eval.namer2_sum312` (amendment A4): {s.get('sum_shim_a4', 'not recorded')}",
          *(f"* {k}: `{v['path']}` (sha256 {v['sha256_16']})" for k, v in res["tables"].items()), ""]
    return "\n".join(L)


def write_identity(res: dict, out_dir) -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    jp, mp = out / f"identity_{res['set']}.json", out / f"identity_{res['set']}.md"
    jp.write_text(json.dumps(res, indent=1, default=float))
    mp.write_text(to_md(res))
    return jp, mp


# ------------------------------------------------------------------------------------------------------------------------------ command line
def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    pi = sub.add_parser("identity")
    pi.add_argument("--sets", nargs="+", choices=list(K.SETS), required=True)
    pi.add_argument("--out", type=Path, required=True)
    pi.add_argument("--cache", type=Path, default=None)
    pi.add_argument("--B", type=int, default=None)
    pm = sub.add_parser("merge-caches")
    pm.add_argument("--out", type=Path, default=ALL_CACHE)
    pm.add_argument("--inputs", type=Path, nargs="+", default=[SET_CACHES[s] for s in K.SETS if SET_CACHES[s].exists()])
    a = ap.parse_args(argv)
    if a.cmd == "merge-caches":
        rep = merge_caches(a.inputs, a.out)
        print(json.dumps(rep, indent=1))
        rp = Path(a.out).with_suffix(".merge_report.json")
        rp.write_text(json.dumps(rep, indent=1))
        return 1 if rep["conflicts"] else 0
    rc = 0
    for s in a.sets:
        try:
            res = identity(s, a.cache, a.B)
        except FileNotFoundError as e:
            res = {"set": s, "status": "FAIL", "error": str(e)}
        jp, mp = write_identity(res, a.out)
        if res["status"] == "FAIL":
            rc = 1
        print(f"{s}: {res['status']}" + ("" if res.get("error") else "  " + "  ".join(f"({k}) {res[k]['status']}" for k in "abcd")) + f"  -> {mp}")
        if res.get("error"):
            print("   ", res["error"])
    return rc


if __name__ == "__main__":
    sys.exit(main())
