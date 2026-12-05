"""voldial_common: what the cell builder, the runner and the collector of the volume-dial study share (docs/VOL_DIAL.md section 0.2): the cells file format, the scene guard, the TEST gate.

Cells file (tab separated, no header, `#` lines ignored), one line per cell:
    celltag  set  scan_dir  capture  sensor  rung  masks  masks_src  knob  budget  split
celltag  names the output directory OUT/<celltag>/<scene>.json (the builder makes it `<set>_<capture>_<sensor>_<rung>_<masks>_<knob>`; a cell is the pair (celltag, scene)).
set      the set label (EASY, VAL, DEV21, ...); for masks "sam" it is also the sub-directory of the SAM dump (<masks_src>/<set>/<scene>.npz, `eval.volseg_run` convention).
capture  T0 / T2 / T6 (or any label); sensor ip / v3b (or any label); rung B / P / NP; masks gt | sam | samdir; masks_src "-" for gt, the SAM dump root for sam, a path template with {scene} for samdir
         (a directory of saved chain masks: label PNGs, instances.json, concepts.json: the `eval.frozen_run.keep_masks` layout); knob a knob-set name defined in the knobs file; budget 1 / 0; split DEV / TEST / VAL / REAL.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

FORBIDDEN_SCENE_RANGES = ((996000, 997999),)          # the new sealed set of track MAIN/seal2: never built, run or read
COLUMNS = ("celltag", "set", "scan_dir", "capture", "sensor", "rung", "masks", "masks_src", "knob", "budget", "split")
MASKS = ("gt", "sam", "samdir")
RUNGS = ("B", "P", "NP")


@dataclass(frozen=True)
class Cell:
    celltag: str
    set: str
    scan_dir: str
    capture: str
    sensor: str
    rung: str
    masks: str
    masks_src: str
    knob: str
    budget: bool
    split: str

    @property
    def scene(self) -> str:
        return Path(self.scan_dir).name


def scene_number(scene: str) -> int | None:
    m = re.fullmatch(r"s(\d+)", str(scene))
    return int(m.group(1)) if m else None


def forbidden_scene(scene: str) -> bool:
    n = scene_number(scene)
    return n is not None and any(lo <= n <= hi for lo, hi in FORBIDDEN_SCENE_RANGES)


def check_scene(scene: str) -> None:
    if forbidden_scene(scene):
        raise PermissionError(f"scene {scene} is in a forbidden range {FORBIDDEN_SCENE_RANGES} (the new sealed set): it is never built, run or read")


def celltag_of(set_: str, capture: str, sensor: str, rung: str, masks: str, knob: str) -> str:
    return "_".join(str(x) for x in (set_, capture, sensor, rung, masks, knob))


def parse_cell(line: str) -> Cell:
    p = line.rstrip("\n").split("\t")
    if len(p) != len(COLUMNS):
        raise ValueError(f"a cells-file line needs {len(COLUMNS)} tab-separated fields {COLUMNS}, got {len(p)}: {line!r}")
    d = dict(zip(COLUMNS, (x.strip() for x in p)))
    if d["rung"] not in RUNGS:
        raise ValueError(f"rung must be one of {RUNGS}: {line!r}")
    if d["masks"] not in MASKS:
        raise ValueError(f"masks must be one of {MASKS}: {line!r}")
    if d["budget"] not in ("0", "1"):
        raise ValueError(f"budget must be 0 or 1: {line!r}")
    return Cell(**{**d, "budget": d["budget"] == "1"})


def read_cells(path) -> list[Cell]:
    return [parse_cell(ln) for ln in Path(path).read_text().splitlines() if ln.strip() and not ln.startswith("#")]


def format_cell(c: Cell) -> str:
    return "\t".join([c.celltag, c.set, c.scan_dir, c.capture, c.sensor, c.rung, c.masks, c.masks_src, c.knob, "1" if c.budget else "0", c.split])


def write_cells(path, cells) -> None:
    Path(path).write_text("".join(format_cell(c) + "\n" for c in cells))


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_frozen(path) -> dict:
    """The committed frozen-choice file that opens the TEST gate (docs/VOL_DIAL.md 0.7):
        {"frozen": true, "configs": [{"name": label, "capture": "T2", "knob": knob-set name (default: name), "knobs": {overrides}, "estimator": "stock|carve|plane|size_rule" (default stock),
                                      "size_rule": {"policy": "P3", "params": {...}} (only for size_rule)}, ...]}
    -> the dict + its sha256 + the allowed knob names (stock always)."""
    j = json.loads(Path(path).read_text())
    if j.get("frozen") is not True or not isinstance(j.get("configs"), list) or not j["configs"]:
        raise ValueError(f"{path} is not a frozen-choice file (needs frozen: true and a non-empty configs list)")
    for c in j["configs"]:
        c.setdefault("knob", c.get("name"))
        c.setdefault("estimator", "stock")
        if not c.get("name") or "knobs" not in c or not isinstance(c["knobs"], dict):
            raise ValueError(f"{path}: every config needs a name and its knobs (the overrides of its knob set): {c}")
        if c["estimator"] not in ("stock", "carve", "plane", "size_rule") or (c["estimator"] == "size_rule" and not c.get("size_rule")):
            raise ValueError(f"{path}: bad estimator in {c}")
    j["sha256"] = sha256_file(path)
    j["allowed_knobs"] = sorted({"stock"} | {str(c["knob"]) for c in j["configs"]})
    return j


def check_test_gate(cells, frozen_path) -> dict | None:
    """TEST cells need the frozen file and only its knob sets (+ stock), each on its own capture; returns the frozen dict (or None when the cells hold no TEST cell)."""
    test = [c for c in cells if c.split == "TEST"]
    if not test:
        return None
    if not frozen_path:
        raise PermissionError(f"{len(test)} TEST cells but no --allow-test FROZEN.json: TEST objects are scored once, at the end, with the frozen choice (docs/VOL_DIAL.md 0.2 and 0.7)")
    fz = load_frozen(frozen_path)
    bad = sorted({c.knob for c in test} - set(fz["allowed_knobs"]))
    if bad:
        raise PermissionError(f"TEST cells with knob sets {bad} that are not in the frozen choice {fz['allowed_knobs']}")
    by_knob = {}
    for c in fz["configs"]:
        by_knob.setdefault(str(c["knob"]), set()).add(c["capture"])
    off = sorted({(c.knob, c.capture) for c in test if c.knob != "stock" and c.capture not in by_knob.get(c.knob, set())})
    if off:
        raise PermissionError(f"TEST cells of knob sets on a capture the frozen choice does not name: {off}")
    return fz


def check_test_knobs(cells, knobs_defs: dict, fz: dict | None) -> None:
    """The knob-set DEFINITION behind a TEST cell must be the frozen one (same resolved settings, same hash), not just the same name."""
    if fz is None:
        return
    from eval import voldial_knobs as K
    frozen = {str(c["knob"]): c["knobs"] for c in fz["configs"]}
    for c in cells:
        if c.split != "TEST" or c.knob == "stock":
            continue
        src = "gt" if c.masks == "gt" else "sam"
        if K.knob_hash(K.resolve(knobs_defs[c.knob], src, c.rung)) != K.knob_hash(K.resolve(frozen[c.knob], src, c.rung)):
            raise PermissionError(f"TEST cell knob set {c.knob!r}: its definition in the knobs file differs from the frozen choice ({knobs_defs[c.knob]} vs {frozen[c.knob]})")
