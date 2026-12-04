"""Data sheets of the real capture session (docs/REAL_SESSION.md): validation, displacement volumes, scan-to-item join.

Three CSV sheets, filled by hand during the session (templates in data/real_session/):

* items sheet  (``sheet_template.csv``): one row per ITEM.  Columns ITEM_COLUMNS: plate id, item id, kind (food | calibration),
  food name (+ accepted aliases), shape class, bagged, mass before / after the scans (g), three displacement readings (g of water
  displaced as read on the scale), the reading of the empty holder / bag (g), water temperature (deg C), the geometric volume of the
  calibration object (mL), kcal per 100 g (optional), notes.
* scans sheet  (``scans_template.csv``): one row per SCAN folder: folder name, plate id, mode (guided | free), repeat (1-3), stop
  reason, valid (yes | no), invalid reason, notes.
* plates sheet (``plates_template.csv``, optional): plate id, plate type, diameter, session order and scan sequence (both drawn with the
  pre-registered seed, see `session_order`), photo file, notes.

Lines starting with ``#`` are comments (the SAMPLE sheets use one).  A blank numeric cell means "not recorded".  Numbers use ``.`` as
the decimal mark and carry no unit text (the unit is in the column name: ``_g``, ``_c``, ``_ml``, ``_cm``).

Displacement (Archimedes, by the scale): the item hangs from a thread or is held by a holder in a beaker of water on the scale, fully
submerged, touching neither wall nor bottom; the scale reading rises by the mass of the displaced water.  Volume of one reading
= (reading - holder blank) / density of water at the recorded temperature (mL).  Item volume = mean of the three readings; SD and
range are reported.  Water density: CIPM-2001 formula of Tanaka et al., Metrologia 38 (2001) 301 (air-free water, 101.325 kPa); the
unit test pins it against standard table values.

Validation levels: ``error`` = the sheet cannot be used as it stands (unparseable, impossible, duplicated, mode contradicts
meta.json); ``warning`` = legal but suspicious or incomplete; the per-item and per-scan ``valid`` flags are the PRE-REGISTERED
exclusion rules of docs/REAL_SESSION_PREREG.md section 5 and use ONLY the sheets and meta.json (never a pipeline result).

    python -m eval.realsession_sheet validate --items I.csv --scans S.csv [--plates P.csv] [--scans-root DIR] [--out validated.json]
    python -m eval.realsession_sheet order --plates P01,P02,... --seed 20261204 [--out order.csv]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

# ----------------------------------------------------------------------------------------------------------------------------
# Columns and pre-registered limits (docs/REAL_SESSION_PREREG.md section 5; every number here is a DESIGN decision made before
# any scan exists, not a value fitted to data; the reasons are given there).
# ----------------------------------------------------------------------------------------------------------------------------

ITEM_COLUMNS = ["plate_id", "item_id", "kind", "food_name", "name_aliases", "shape_class", "bagged", "mass_before_g", "mass_after_g",
                "disp_1_g", "disp_2_g", "disp_3_g", "holder_blank_g", "water_temp_c", "known_volume_ml", "kcal_per_100g", "notes"]
SCAN_COLUMNS = ["scan_folder", "plate_id", "mode", "repeat", "stop_reason", "scan_valid", "invalid_reason", "notes"]
PLATE_COLUMNS = ["plate_id", "plate_type", "diameter_cm", "session_order", "scan_sequence", "photo_file", "notes"]

KINDS = ("food", "calibration")
SHAPE_CLASSES = ("round", "pile", "thin", "undercut", "other")
MODES = ("guided", "free")
STOP_REASONS = ("covered", "timeout", "user", "free")

LIMITS = {
    "mass_g": (1.0, 2000.0),            # a kitchen scale; below 1 g it is probably kg
    "reading_g": (1.0, 3000.0),         # scale rise on submersion
    "holder_blank_g": (0.0, 200.0),
    "water_temp_c": (5.0, 35.0),
    "known_volume_ml": (5.0, 3000.0),
    "kcal_per_100g": (0.0, 900.0),
    "plate_diameter_cm": (15.0, 40.0),
    "min_volume_ml": 20.0,              # items below this are not scored for volume (0.1 g resolution = 0.5 % at 20 mL; blank dominates)
    "spread_abs_ml": 1.0,               # readings must agree within max(1 mL, 2 % of the mean)
    "spread_rel": 0.02,
    "mass_drift_pct": 3.0,              # |after - before| / before (evaporation, crumbs, juice); half of it is under the +-3 % claim
    "calibration_check_pct": 2.0,       # displacement vs geometry of the calibration object (procedure check)
    "implied_density_g_ml": (0.2, 1.8), # mass / volume of a FOOD outside this: typo suspicion
    "min_saved_frames": 96,             # docs/REAL_CHECK.md section 6: at least 96 frames
    "similar_volume_ratio": 1.3,        # two items on a plate closer than this in volume are hard to tell apart (warning)
}
DESIGN = {"plates": 12, "items_per_plate": 2, "min_foods": 8, "guided_repeats": 3, "free_scans": 1}


def water_density_g_ml(temp_c: float) -> float:
    """Density of air-free water (g/mL), CIPM-2001 / Tanaka et al. (2001); valid 0-40 deg C."""
    a1, a2, a3, a4, a5 = -3.983035, 301.797, 522528.9, 69.34881, 999.974950
    return a5 * (1.0 - ((temp_c + a1) ** 2 * (temp_c + a2)) / (a3 * (temp_c + a4))) / 1000.0


# ----------------------------------------------------------------------------------------------------------------------------
# Issues and parsing helpers
# ----------------------------------------------------------------------------------------------------------------------------

class Issues:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, level: str, where: str, field: str, msg: str) -> None:
        self.items.append({"level": level, "where": where, "field": field, "msg": msg})

    def error(self, where: str, field: str, msg: str) -> None:
        self.add("error", where, field, msg)

    def warn(self, where: str, field: str, msg: str) -> None:
        self.add("warning", where, field, msg)

    @property
    def errors(self) -> list[dict]:
        return [i for i in self.items if i["level"] == "error"]

    @property
    def warnings(self) -> list[dict]:
        return [i for i in self.items if i["level"] == "warning"]


_UNIT_TEXT = re.compile(r"[A-Za-z%]")


def read_rows(path: str | Path, columns: list[str], issues: Issues, sheet: str, required: bool = True) -> list[dict]:
    """CSV rows as dicts of stripped strings; `#` lines skipped; header checked against `columns`."""
    path = Path(path)
    lines = [ln for ln in path.read_text(encoding="utf-8-sig").splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        issues.error(sheet, "-", "empty sheet")
        return []
    rdr = csv.DictReader(lines)
    head = [h.strip() for h in (rdr.fieldnames or [])]
    missing = [c for c in columns if c not in head]
    extra = [h for h in head if h not in columns]
    if missing:
        (issues.error if required else issues.warn)(sheet, "header", f"missing columns {missing}")
    if extra:
        issues.warn(sheet, "header", f"unknown columns ignored {extra}")
    rows = []
    for r in rdr:
        rows.append({k.strip(): (v or "").strip() for k, v in r.items() if k is not None})
    return rows


def parse_number(cell: str, where: str, field: str, issues: Issues, lo: float | None = None, hi: float | None = None) -> float | None:
    """float, or None when blank / unusable (an error is recorded for unusable text, for out-of-range values)."""
    if cell == "" or cell is None:
        return None
    if "," in cell and "." not in cell and re.fullmatch(r"-?\d+,\d+", cell):
        issues.error(where, field, f"decimal comma in {cell!r}: use '.'")
        return None
    if _UNIT_TEXT.search(cell.replace("e-", "").replace("E-", "").replace("e+", "").replace("E+", "")):
        issues.error(where, field, f"unit or text in numeric cell {cell!r}: the unit is in the column name")
        return None
    try:
        v = float(cell)
    except ValueError:
        issues.error(where, field, f"not a number: {cell!r}")
        return None
    if not math.isfinite(v):
        issues.error(where, field, f"not finite: {cell!r}")
        return None
    if lo is not None and v < lo:
        issues.error(where, field, f"{v:g} below the plausible minimum {lo:g}" + (" (kg instead of g?)" if field.endswith("_g") and v < 1 else ""))
        return None
    if hi is not None and v > hi:
        issues.error(where, field, f"{v:g} above the plausible maximum {hi:g}")
        return None
    return v


def _mean_sd(xs: list[float]) -> tuple[float, float]:
    m = sum(xs) / len(xs)
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) if len(xs) > 1 else 0.0
    return m, sd


# ----------------------------------------------------------------------------------------------------------------------------
# Items sheet
# ----------------------------------------------------------------------------------------------------------------------------

_PLATE_RE = re.compile(r"^[PEC]\d{2}$")
_ITEM_RE = re.compile(r"^[PEC]\d{2}[a-z]$")


def _singular(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith("oes"):                       # potatoes, tomatoes
        return w[:-2]
    if w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def norm_name(n: str) -> str:
    """Name normalisation: lower case, `-` / `_` to space, plural dropped (the rule of eval.realcheck_namescore, extended to -oes / -ies)."""
    return " ".join(_singular(w) for w in str(n or "").lower().replace("-", " ").replace("_", " ").split())


def validate_items(rows: list[dict], issues: Issues) -> list[dict]:
    out: list[dict] = []
    seen: dict[str, int] = {}
    L = LIMITS
    for k, r in enumerate(rows, start=2):                       # row 1 = header
        iid = r.get("item_id", "")
        where = f"items row {k} ({iid or r.get('plate_id', '?')})"
        it: dict = {"row": k, "plate_id": r.get("plate_id", ""), "item_id": iid, "invalid_reasons": [], "mass_invalid_reasons": []}
        if not _PLATE_RE.match(it["plate_id"]):
            issues.error(where, "plate_id", f"plate id {it['plate_id']!r} is not of the form P01 / E01 / C01")
        if not _ITEM_RE.match(iid):
            issues.error(where, "item_id", f"item id {iid!r} is not of the form P01a")
        elif iid[:3] != it["plate_id"]:
            issues.error(where, "item_id", f"item id {iid!r} does not belong to plate {it['plate_id']!r}")
        if iid in seen:
            issues.error(where, "item_id", f"duplicate item id (first at row {seen[iid]})")
        seen.setdefault(iid, k)
        kind = r.get("kind", "")
        if kind not in KINDS:
            issues.error(where, "kind", f"kind {kind!r} not in {KINDS}")
        if kind == "calibration" and not it["plate_id"].startswith("C"):
            issues.warn(where, "kind", "calibration object not on a C-plate")
        if kind == "food" and it["plate_id"][:1] == "E":
            issues.error(where, "plate_id", "an empty-plate control (E..) cannot carry an item")
        it["kind"] = kind
        it["food_name"] = r.get("food_name", "")
        if not it["food_name"]:
            issues.warn(where, "food_name", "food name missing")
        it["name_aliases"] = [a.strip() for a in r.get("name_aliases", "").split(";") if a.strip()]
        shape = r.get("shape_class", "")
        if shape not in SHAPE_CLASSES:
            issues.warn(where, "shape_class", f"shape class {shape!r} not in {SHAPE_CLASSES}")
        it["shape_class"] = shape
        bagged = r.get("bagged", "").lower()
        if bagged not in ("yes", "no"):
            issues.warn(where, "bagged", "bagged must be yes or no")
        it["bagged"] = bagged
        mb = parse_number(r.get("mass_before_g", ""), where, "mass_before_g", issues, *L["mass_g"])
        ma = parse_number(r.get("mass_after_g", ""), where, "mass_after_g", issues, *L["mass_g"])
        rd = [parse_number(r.get(f"disp_{j}_g", ""), where, f"disp_{j}_g", issues, *L["reading_g"]) for j in (1, 2, 3)]
        blank = parse_number(r.get("holder_blank_g", ""), where, "holder_blank_g", issues, *L["holder_blank_g"])
        temp = parse_number(r.get("water_temp_c", ""), where, "water_temp_c", issues, *L["water_temp_c"])
        known = parse_number(r.get("known_volume_ml", ""), where, "known_volume_ml", issues, *L["known_volume_ml"])
        kcal = parse_number(r.get("kcal_per_100g", ""), where, "kcal_per_100g", issues, *L["kcal_per_100g"])
        it.update(mass_before_g=mb, mass_after_g=ma, readings_g=rd, holder_blank_g=blank if blank is not None else 0.0,
                  water_temp_c=temp, known_volume_ml=known, kcal_per_100g=kcal, notes=r.get("notes", ""))
        if kind == "calibration" and known is None:
            issues.warn(where, "known_volume_ml", "calibration object without a geometric volume: the procedure check is skipped")
        if kind == "food" and known is not None:
            issues.warn(where, "known_volume_ml", "known_volume_ml is for calibration objects only; ignored")

        # ---- displacement volume
        missing = [f"disp_{j + 1}_g" for j, v in enumerate(rd) if v is None]
        if missing:
            it["invalid_reasons"].append(f"missing displacement readings {missing}")
            issues.warn(where, "disp", f"missing readings {missing}")
        if temp is None:
            it["invalid_reasons"].append("water temperature missing")
            issues.warn(where, "water_temp_c", "water temperature missing")
        it["vol_readings_ml"] = None
        it["vol_mean_ml"] = it["vol_sd_ml"] = it["vol_cv_pct"] = it["vol_range_ml"] = None
        if not missing and temp is not None:
            rho = water_density_g_ml(temp)
            vols = [(g - it["holder_blank_g"]) / rho for g in rd]
            if any(v <= 0 for v in vols):
                it["invalid_reasons"].append("reading not above the holder blank")
                issues.error(where, "disp", "a reading is not above the holder blank")
            else:
                m, sd = _mean_sd(vols)
                rng = max(vols) - min(vols)
                it.update(vol_readings_ml=vols, vol_mean_ml=m, vol_sd_ml=sd, vol_cv_pct=100 * sd / m, vol_range_ml=rng, rho_water=rho)
                if rng > max(L["spread_abs_ml"], L["spread_rel"] * m):
                    it["invalid_reasons"].append(f"displacement readings differ by {rng:.2f} mL (limit {max(L['spread_abs_ml'], L['spread_rel'] * m):.2f})")
                    issues.warn(where, "disp", it["invalid_reasons"][-1])
                if m < L["min_volume_ml"]:
                    it["invalid_reasons"].append(f"volume {m:.1f} mL below the {L['min_volume_ml']:g} mL floor")
                    issues.warn(where, "disp", it["invalid_reasons"][-1])
        # ---- mass
        it["mass_truth_g"] = it["mass_drift_pct"] = None
        if mb is None or ma is None:
            it["mass_invalid_reasons"].append("mass before / after missing")
            issues.warn(where, "mass", "mass before and after are both needed")
        else:
            it["mass_truth_g"] = 0.5 * (mb + ma)
            it["mass_drift_pct"] = 100 * abs(ma - mb) / mb
            if it["mass_drift_pct"] > L["mass_drift_pct"]:
                it["mass_invalid_reasons"].append(f"mass changed by {it['mass_drift_pct']:.1f} % during the scans (limit {L['mass_drift_pct']:g} %)")
                issues.warn(where, "mass", it["mass_invalid_reasons"][-1])
        it["kcal_truth"] = (it["mass_truth_g"] * kcal / 100.0) if (it["mass_truth_g"] is not None and kcal is not None) else None
        # ---- plausibility of food density, calibration check
        if kind == "food" and it["mass_truth_g"] is not None and it["vol_mean_ml"]:
            it["implied_density_g_ml"] = it["mass_truth_g"] / it["vol_mean_ml"]
            lo, hi = L["implied_density_g_ml"]
            if not lo <= it["implied_density_g_ml"] <= hi:
                issues.warn(where, "mass/volume", f"implied density {it['implied_density_g_ml']:.2f} g/mL outside [{lo}, {hi}]: typo in a mass or a reading?")
        it["calibration_check_pct"] = None
        if kind == "calibration" and known and it["vol_mean_ml"]:
            it["calibration_check_pct"] = 100 * (it["vol_mean_ml"] - known) / known
            if abs(it["calibration_check_pct"]) > L["calibration_check_pct"]:
                issues.warn(where, "known_volume_ml", f"displacement differs from the geometric volume by {it['calibration_check_pct']:+.1f} % "
                            f"(limit {L['calibration_check_pct']:g} %): the displacement procedure is not validated")
        it["valid_volume"] = not it["invalid_reasons"]
        it["valid_mass"] = not it["mass_invalid_reasons"]
        out.append(it)
    return out


def check_design(items: list[dict], issues: Issues) -> dict:
    """Design completeness against the protocol (warnings only)."""
    food = [i for i in items if i["kind"] == "food"]
    plates = sorted({i["plate_id"] for i in food})
    names = {norm_name(i["food_name"]) for i in food if i["food_name"]}
    shapes = Counter(i["shape_class"] for i in food)
    per_plate = Counter(i["plate_id"] for i in food)
    d = {"food_plates": len(plates), "food_items": len(food), "distinct_foods": len(names), "shape_classes": dict(shapes),
         "items_per_plate": dict(per_plate)}
    if len(plates) != DESIGN["plates"]:
        issues.warn("design", "plates", f"{len(plates)} food plates (protocol: {DESIGN['plates']})")
    if len(food) != DESIGN["plates"] * DESIGN["items_per_plate"]:
        issues.warn("design", "items", f"{len(food)} food items (protocol: {DESIGN['plates'] * DESIGN['items_per_plate']})")
    if len(names) < DESIGN["min_foods"]:
        issues.warn("design", "foods", f"{len(names)} distinct foods (protocol: at least {DESIGN['min_foods']})")
    for s in ("round", "pile", "thin", "undercut"):
        if shapes.get(s, 0) == 0:
            issues.warn("design", "shape_class", f"no item of shape class {s!r} (protocol asks for each of round / pile / thin / undercut)")
    for p, n in per_plate.items():
        if n != DESIGN["items_per_plate"]:
            issues.warn("design", p, f"plate {p} has {n} food items (protocol: {DESIGN['items_per_plate']})")
    by_plate: dict[str, list[dict]] = defaultdict(list)
    for i in food:
        by_plate[i["plate_id"]].append(i)
    for p, its in by_plate.items():
        names_p = [norm_name(i["food_name"]) for i in its if i["food_name"]]
        if len(names_p) != len(set(names_p)):
            issues.error(f"plate {p}", "food_name", "two items of the same name on one plate: items cannot be matched by name")
        vols = [i["vol_mean_ml"] for i in its if i["vol_mean_ml"]]
        if len(vols) == 2 and max(vols) / min(vols) < LIMITS["similar_volume_ratio"]:
            issues.warn(f"plate {p}", "volumes", f"the two items differ by only {max(vols) / min(vols):.2f}x in volume (< {LIMITS['similar_volume_ratio']}x): "
                        "matching by volume would be unreliable")
    return d


# ----------------------------------------------------------------------------------------------------------------------------
# Scans sheet, plates sheet, join
# ----------------------------------------------------------------------------------------------------------------------------

def _meta(scans_root: Path | None, folder: str) -> dict | None:
    if scans_root is None:
        return None
    p = Path(scans_root) / folder / "meta.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except json.JSONDecodeError:
        return {"_unreadable": True}


def validate_scans(rows: list[dict], plate_ids: set[str], issues: Issues, scans_root: Path | None = None) -> list[dict]:
    out: list[dict] = []
    seen_folder: dict[str, int] = {}
    seen_slot: dict[tuple, int] = {}
    for k, r in enumerate(rows, start=2):
        folder = r.get("scan_folder", "")
        where = f"scans row {k} ({folder or '?'})"
        if not folder and not r.get("scan_valid", ""):
            issues.warn(where, "scan_folder", f"planned scan {r.get('plate_id', '?')} {r.get('mode', '?')} {r.get('repeat', '?')} has no folder yet "
                        "(not recorded; left out)")
            continue
        s: dict = {"row": k, "scan_folder": folder, "plate_id": r.get("plate_id", ""), "mode": r.get("mode", ""),
                   "stop_reason": r.get("stop_reason", ""), "invalid_reasons": [], "notes": r.get("notes", "")}
        if not folder or "/" in folder or " " in folder:
            issues.error(where, "scan_folder", "scan folder name empty or contains '/' or a space")
        if folder in seen_folder:
            issues.error(where, "scan_folder", f"duplicate scan folder (first at row {seen_folder[folder]})")
        seen_folder.setdefault(folder, k)
        if s["plate_id"] not in plate_ids:
            issues.error(where, "plate_id", f"plate {s['plate_id']!r} has no row in the items sheet / plates sheet")
        if s["mode"] not in MODES:
            issues.error(where, "mode", f"mode {s['mode']!r} not in {MODES}")
        rep = parse_number(r.get("repeat", ""), where, "repeat", issues, 1, 9)
        s["repeat"] = int(rep) if rep is not None and float(rep).is_integer() else None
        if s["repeat"] is None:
            issues.error(where, "repeat", f"repeat {r.get('repeat', '')!r} must be an integer 1-3")
        elif s["mode"] == "guided" and s["repeat"] > DESIGN["guided_repeats"]:
            issues.error(where, "repeat", f"guided repeat {s['repeat']} > {DESIGN['guided_repeats']}")
        elif s["mode"] == "free" and s["repeat"] != 1:
            issues.error(where, "repeat", "a free scan has repeat 1")
        slot = (s["plate_id"], s["mode"], s["repeat"])
        if slot in seen_slot:
            issues.error(where, "repeat", f"duplicate (plate, mode, repeat) {slot} (first at row {seen_slot[slot]})")
        seen_slot.setdefault(slot, k)
        sr = s["stop_reason"]
        if s["mode"] == "free" and sr not in ("free", ""):
            issues.warn(where, "stop_reason", "a free scan has stop_reason 'free'")
        if s["mode"] == "guided" and sr not in ("covered", "timeout", "user"):
            issues.warn(where, "stop_reason", f"guided scan stop_reason {sr!r} not in covered / timeout / user")
        valid = r.get("scan_valid", "").lower()
        if valid not in ("yes", "no"):
            issues.warn(where, "scan_valid", "scan_valid must be yes or no (treated as yes)")
            valid = "yes"
        if valid == "no":
            s["invalid_reasons"].append(r.get("invalid_reason", "") or "marked invalid in the sheet")
            if not r.get("invalid_reason", ""):
                issues.warn(where, "invalid_reason", "an invalid scan needs a reason")
        # name convention: <stamp>_<plate lower>_<g|f><n>
        m = re.search(r"_([pec]\d{2})_([gf])(\d)$", folder)
        if m is None:
            issues.warn(where, "scan_folder", "folder name does not end with _<plate>_<g|f><n> (the scan-name convention of the protocol)")
        else:
            if m.group(1).upper() != s["plate_id"]:
                issues.error(where, "plate_id", f"folder name says plate {m.group(1).upper()}, sheet says {s['plate_id']}")
            if {"g": "guided", "f": "free"}[m.group(2)] != s["mode"]:
                issues.error(where, "mode", f"folder name says {m.group(2)}, sheet says {s['mode']}")
            if s["repeat"] is not None and int(m.group(3)) != s["repeat"]:
                issues.error(where, "repeat", f"folder name says repeat {m.group(3)}, sheet says {s['repeat']}")
        # meta.json cross-check
        meta = _meta(scans_root, folder)
        s["meta_checked"] = meta is not None
        if meta is not None:
            if not meta or meta.get("_unreadable"):
                issues.error(where, "scan_folder", "folder or meta.json not found / unreadable under --scans-root")
            else:
                if meta.get("scanMode") not in (None, "plated"):
                    issues.warn(where, "scan_folder", f"meta.json scanMode is {meta.get('scanMode')!r}, expected 'plated'")
                gm = meta.get("guideMode")
                s["meta_guide_mode"] = gm
                if gm is None:
                    issues.warn(where, "mode", "meta.json has no guideMode (scan from a build without the free-scan switch)")
                elif gm != s["mode"]:
                    issues.error(where, "mode", f"sheet says {s['mode']}, meta.json guideMode is {gm!r}")
                if meta.get("trackingFailure"):
                    s["invalid_reasons"].append("runaway / tracking failure recorded in meta.json")
                sf = meta.get("savedFrames")
                s["saved_frames"] = sf
                if isinstance(sf, int) and sf < LIMITS["min_saved_frames"]:
                    s["invalid_reasons"].append(f"only {sf} frames saved (minimum {LIMITS['min_saved_frames']})")
                if sf is None:
                    s["invalid_reasons"].append("meta.json has no savedFrames (scan not finished)")
                s["sensor"] = meta.get("sensor")
                if meta.get("sensor") not in (None, "lidar_rear"):
                    issues.error(where, "scan_folder", f"sensor {meta.get('sensor')!r}: only rear LiDAR scans are in scope")
        s["valid"] = not s["invalid_reasons"]
        out.append(s)
    return out


def check_scan_coverage(scans: list[dict], plates: dict[str, str], issues: Issues) -> dict:
    """Per plate: guided repeats 1-3 and one free scan (food / calibration plates); controls need one scan of each mode."""
    by: dict[str, list[dict]] = defaultdict(list)
    for s in scans:
        by[s["plate_id"]].append(s)
    summary = {}
    for p, kind in sorted(plates.items()):
        sc = by.get(p, [])
        g = sorted(s["repeat"] for s in sc if s["mode"] == "guided" and s["repeat"])
        f = [s for s in sc if s["mode"] == "free"]
        want_g = DESIGN["guided_repeats"] if kind != "control" else 1
        if len(g) < want_g:
            issues.warn(f"plate {p}", "scans", f"{len(g)} guided scans (protocol: {want_g})")
        if len(f) < DESIGN["free_scans"]:
            issues.warn(f"plate {p}", "scans", f"{len(f)} free scans (protocol: {DESIGN['free_scans']})")
        summary[p] = {"guided": g, "free": len(f), "valid_guided": sum(1 for s in sc if s["mode"] == "guided" and s["valid"]),
                      "valid_free": sum(1 for s in f if s["valid"])}
    for p in by:
        if p not in plates:
            issues.error(f"plate {p}", "scans", "scans for a plate that is not in the items / plates sheet")
    return summary


def validate_plates(rows: list[dict], issues: Issues) -> list[dict]:
    out, seen = [], set()
    for k, r in enumerate(rows, start=2):
        where = f"plates row {k} ({r.get('plate_id', '?')})"
        pid = r.get("plate_id", "")
        if not _PLATE_RE.match(pid):
            issues.error(where, "plate_id", f"plate id {pid!r} is not of the form P01 / E01 / C01")
        if pid in seen:
            issues.error(where, "plate_id", "duplicate plate id")
        seen.add(pid)
        d = parse_number(r.get("diameter_cm", ""), where, "diameter_cm", issues, *LIMITS["plate_diameter_cm"])
        o = parse_number(r.get("session_order", ""), where, "session_order", issues, 1, 99)
        if "bowl" in r.get("plate_type", "").lower() or "towel" in r.get("plate_type", "").lower():
            issues.error(where, "plate_type", "bowls and towels are out of scope: plates only")
        out.append({"plate_id": pid, "plate_type": r.get("plate_type", ""), "diameter_cm": d, "session_order": int(o) if o else None,
                    "scan_sequence": r.get("scan_sequence", ""), "photo_file": r.get("photo_file", ""), "notes": r.get("notes", "")})
    return out


def join(items: list[dict], scans: list[dict]) -> list[dict]:
    """One row per (scan, item on that scan's plate): the unit the scorer works on."""
    by_plate: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        by_plate[it["plate_id"]].append(it)
    rows = []
    for s in scans:
        for it in by_plate.get(s["plate_id"], []):
            rows.append({
                "scan_folder": s["scan_folder"], "plate_id": s["plate_id"], "mode": s["mode"], "repeat": s["repeat"],
                "stop_reason": s["stop_reason"], "scan_valid": s["valid"], "item_id": it["item_id"], "kind": it["kind"],
                "food_name": it["food_name"], "name_aliases": it["name_aliases"], "shape_class": it["shape_class"],
                "vol_truth_ml": it["vol_mean_ml"], "vol_truth_sd_ml": it["vol_sd_ml"], "valid_volume": it["valid_volume"],
                "mass_truth_g": it["mass_truth_g"], "valid_mass": it["valid_mass"], "kcal_truth": it["kcal_truth"],
                "known_volume_ml": it["known_volume_ml"]})
    return rows


def validate_session(items_path, scans_path, plates_path=None, scans_root=None) -> dict:
    """Validate the sheets and join them.  Returns a JSON-able dict with items, scans, plates, pairs, errors, warnings, summary."""
    issues = Issues()
    item_rows = read_rows(items_path, ITEM_COLUMNS, issues, "items sheet")
    items = validate_items(item_rows, issues)
    scan_rows = read_rows(scans_path, SCAN_COLUMNS, issues, "scans sheet")
    plates_rows = read_rows(plates_path, PLATE_COLUMNS, issues, "plates sheet", required=False) if plates_path else []
    plates = validate_plates(plates_rows, issues) if plates_rows else []
    plate_kind: dict[str, str] = {}
    for it in items:
        plate_kind[it["plate_id"]] = "calibration" if it["kind"] == "calibration" else "food"
    for p in plates:
        plate_kind.setdefault(p["plate_id"], "control" if p["plate_id"].startswith("E") else "food")
    for r in scan_rows:                                           # an E.. plate has no item row: it is a control by its id
        if re.fullmatch(r"E\d{2}", r.get("plate_id", "")):
            plate_kind.setdefault(r["plate_id"], "control")
    design = check_design(items, issues)
    scans = validate_scans(scan_rows, set(plate_kind), issues, Path(scans_root) if scans_root else None)
    coverage = check_scan_coverage(scans, plate_kind, issues)
    pairs = join(items, scans)
    n_valid_items = sum(1 for i in items if i["kind"] == "food" and i["valid_volume"])
    summary = {
        "items": len(items), "food_items": sum(1 for i in items if i["kind"] == "food"), "valid_volume_food_items": n_valid_items,
        "valid_mass_food_items": sum(1 for i in items if i["kind"] == "food" and i["valid_mass"]),
        "scans": len(scans), "valid_scans": sum(1 for s in scans if s["valid"]), "pairs": len(pairs),
        "errors": len(issues.errors), "warnings": len(issues.warnings), "design": design, "scan_coverage": coverage,
        "plate_kinds": plate_kind,
    }
    return {"items": items, "scans": scans, "plates": plates, "pairs": pairs, "errors": issues.errors, "warnings": issues.warnings,
            "summary": summary}


# ----------------------------------------------------------------------------------------------------------------------------
# Randomised order (pre-registered seed): plate order and the slot of the free scan among the four scans of a plate
# ----------------------------------------------------------------------------------------------------------------------------

def session_order(plate_ids: list[str], seed: int) -> list[dict]:
    """Seeded random order of plates and, per plate, the slot of the free scan among its scans.  Food / calibration plates: the
    guided scans g1 g2 g3 in numeric order with the free scan f inserted at a random one of the 4 positions; controls (E..): g1
    and f in random order.  `random.Random(seed)` (Mersenne Twister), so the draw can be regenerated anywhere."""
    rng = random.Random(seed)
    ids = sorted(plate_ids)
    rng.shuffle(ids)
    out = []
    for pos, p in enumerate(ids, start=1):
        slots = ["g1"] if p.startswith("E") else ["g1", "g2", "g3"]
        slots.insert(rng.randrange(len(slots) + 1), "f")
        out.append({"session_order": pos, "plate_id": p, "scan_sequence": " ".join(slots)})
    return out


# ----------------------------------------------------------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------------------------------------------------------

def _print_report(res: dict, limit: int = 40) -> None:
    s = res["summary"]
    print(f"items {s['items']} (food {s['food_items']}, valid for volume {s['valid_volume_food_items']}, valid for mass {s['valid_mass_food_items']}); "
          f"scans {s['scans']} (valid {s['valid_scans']}); item-scan pairs {s['pairs']}")
    for lvl in ("errors", "warnings"):
        xs = res[lvl]
        print(f"{lvl.upper()}: {len(xs)}")
        for i in xs[:limit]:
            print(f"  [{i['level']}] {i['where']} / {i['field']}: {i['msg']}")
        if len(xs) > limit:
            print(f"  ... {len(xs) - limit} more (see --out)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("--items", type=Path, required=True)
    v.add_argument("--scans", type=Path, required=True)
    v.add_argument("--plates", type=Path)
    v.add_argument("--scans-root", type=Path, help="folder holding the scan folders: cross-checks meta.json (guideMode, frames, tracking failure)")
    v.add_argument("--out", type=Path, help="write the validated session (JSON)")
    v.add_argument("--allow-incomplete", action="store_true", help="exit 0 although warnings exist (errors still fail)")
    o = sub.add_parser("order")
    o.add_argument("--plates", required=True, help="comma-separated plate ids")
    o.add_argument("--seed", type=int, required=True)
    o.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "order":
        rows = session_order([p.strip() for p in a.plates.split(",") if p.strip()], a.seed)
        text = "session_order,plate_id,scan_sequence\n" + "".join(f"{r['session_order']},{r['plate_id']},{r['scan_sequence']}\n" for r in rows)
        if a.out:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.write_text(text)
        print(text, end="")
        return 0
    res = validate_session(a.items, a.scans, a.plates, a.scans_root)
    _print_report(res)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1, default=str))
    if res["errors"]:
        return 2
    return 0 if (a.allow_incomplete or not res["warnings"]) else 1


if __name__ == "__main__":
    sys.exit(main())
