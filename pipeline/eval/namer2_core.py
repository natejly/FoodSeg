"""namer2_core: the shared definitions of track MAIN/namer2 (docs/NAMER2.md, section 0 is the declaration): prompts (verbatim), answer schemas, list construction, answer parsing,
the rule that carries an arm's name to a scored row, and the file layout.  Standard library plus eval.cropname_arms only (no foodscan, no numpy): it also runs in the cluster's vLLM environment.

LAYOUT (local root NM2 = /home/nate/data/foodseg_main/namer2, outside git; the cluster mirror is $S/namer2)
    data/<set>/instances.jsonl        one JSON per pass-A instance of the T2 capture: set, scene, inst, crops (file names relative to a crops root), list10, list30, a5_name.
                                      NOTHING derived from the ground truth is in it (no gid, no true name, no family).
    data/<set>/crops/<scene>/<inst>_<r>_dim.jpg    the five crops A5 saw (896 px); on the cluster the crops root is the run tree's bundle/T2/sam
    out/<arm>/<set>.jsonl             one JSON per instance and arm: set, scene, inst, arm, status (ok | none | bad | error), choice, names, list, pt, ct, usd
    Sets: val (95 plates), dev (21), sealed (285).  Arms: see ARMS.
"""
from __future__ import annotations

import json
from pathlib import Path

from eval import cropname_arms as A

NM2 = Path("/home/nate/data/foodseg_main/namer2")
SETS = ("val", "dev", "sealed")
NONE = "none of these"
MAX_CROPS = 5
SEED_PILOT = 20261204            # pilot draw, order of the sealed plates for the paid arms (docs/NAMER2.md 0.9)
SEED_BOOT = 20261205             # scene-clustered bootstrap (docs/NAMER2.md 0.1)

# arm -> (kind, list source, model class); kind choose = closed list + none, free = three free names
ARMS = {
    "N1": ("choose", "list10", "open"),
    "X1": ("choose", "list30", "open"),
    "X2": ("free", None, "open"),          # N3o: open free naming alone; the same call gives N5 its free names
    "N5": ("choose", "union_open", "open"),
    "N2": ("choose", "list10", "api"),
    "N3": ("free", None, "api"),
    "N4": ("choose", "union_api", "api"),
}
FREE_OF = {"N5": "X2", "N4": "N3"}        # the arm whose free names are added to the list


HOW = A.HOW["dim"]

CHOOSER_PROMPT = (
    "These {n} image(s) show the SAME single food item on a plate or in a bowl, from different viewpoints. {how} "
    "Which of the following food names is the best name for that one item? Candidates: {cands}. "
    "Choose exactly one candidate, copied exactly, or choose '" + NONE + "' if no candidate is a good name for the item. "
    "The lighting and colours of the photos may be unusual. Do not explain. Answer with JSON only: {{\"name\": str}}")

FREE_PROMPT = (
    "These {n} image(s) show the SAME single food item on a plate or in a bowl, from different viewpoints. {how} "
    "Name that one food item with the MOST SPECIFIC common English name a diner would use, "
    "never a category word such as 'fruit', 'vegetable', 'meat', 'food' or 'snack'. Name the item itself, not the plate and not neighbouring foods. "
    "Give your three best names, most likely first. "
    "The lighting and colours of the photos may be unusual. Do not explain. Answer with JSON only: {{\"name_1\": str, \"name_2\": str, \"name_3\": str}}")

FREE_KEYS = ("name_1", "name_2", "name_3")


def chooser_text(n_images: int, cands: list[str]) -> str:
    """The chooser prompt for n images and a candidate list WITHOUT the none entry (it is appended here, last)."""
    return CHOOSER_PROMPT.format(n=n_images, how=HOW, cands="; ".join(list(cands) + [NONE]))


def chooser_schema(cands: list[str]) -> dict:
    return A.closed_schema(list(cands) + [NONE])


def free_text(n_images: int) -> str:
    return FREE_PROMPT.format(n=n_images, how=HOW)


def free_schema() -> dict:
    s = {"type": "string"}
    return {"type": "object", "properties": {k: s for k in FREE_KEYS}, "required": list(FREE_KEYS), "additionalProperties": False}


def union_list(list10: list[str], free_names: list[str] | None) -> list[str]:
    """pooled top-10, then the free names of the same instance (answer order, at most three) whose normalised string is not already in the list (docs/NAMER2.md 0.4)."""
    out = list(list10)
    seen = {A._n(x) for x in out}
    add = 0
    for nm in free_names or []:
        k = A._n(nm) if nm else ""
        if k and k not in seen and add < 3:
            out.append(A.clean_name(nm))
            seen.add(k)
            add += 1
    return out


def parse_choice(text: str, cands: list[str]) -> tuple[str, str | None]:
    """(status, name) of a chooser answer: ok + the candidate (exact, else normalised match), none + None for the none entry, bad + None for anything else (not JSON, not in the list)."""
    j = A.parse_json(text or "")
    nm = j.get("name") if isinstance(j, dict) else None
    if not nm:
        return "bad", None
    c = A.clean_name(nm)
    if c == NONE:
        return "none", None
    if c in cands:
        return "ok", c
    m = {A._n(x): x for x in cands}
    got = m.get(A._n(c))
    return ("ok", got) if got else ("bad", None)


def parse_free(text: str) -> list[str]:
    """The cleaned free names of an answer in order (empty names dropped, duplicates by normalised string dropped); [] if nothing parses."""
    j = A.parse_json(text or "")
    if not isinstance(j, dict):
        return []
    out, seen = [], set()
    for k in FREE_KEYS:
        v = j.get(k)
        c = A.clean_name(v) if v else ""
        if c and A._n(c) not in seen:
            seen.add(A._n(c))
            out.append(c)
    return out


def row_name(n0_name: str, a5_name: str | None, arm_name: str | None, norm=None) -> str:
    """The name a scored row takes in an arm (docs/NAMER2.md 0.2): no arm name -> N0's final name; the arm's name equals A5's choice at the exact level -> N0's final name; else the arm's name.
    `norm` = the scorer's norm_name (eval.cropname_core.norm_name); defaults to cropname_arms._n (same rule)."""
    norm = norm or A._n
    if not arm_name:
        return n0_name
    if a5_name and norm(arm_name) == norm(a5_name):
        return n0_name
    return arm_name


# ---------------------------------------------------------------- files
def read_jsonl(path) -> list[dict]:
    p = Path(path)
    return [json.loads(ln) for ln in p.read_text().splitlines() if ln.strip()] if p.exists() else []


def write_jsonl(path, rows: list[dict]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows))
    tmp.replace(p)


def ikey(r: dict) -> tuple[str, str, str]:
    return (r["set"], r["scene"], str(r["inst"]))


def instance_task(r: dict, kind: str, cands: list[str] | None) -> tuple[str, dict]:
    """(prompt text, answer schema) of one instance and one arm kind ('choose' with its candidate list, or 'free'); n = number of crops of the instance."""
    n = min(len(r["crops"]), MAX_CROPS)
    if kind == "free":
        return free_text(n), free_schema()
    return chooser_text(n, cands or []), chooser_schema(cands or [])


def out_record(r: dict, arm: str, status: str, choice: str | None = None, names: list[str] | None = None, lst: list[str] | None = None, pt: int = 0, ct: int = 0, usd: float | None = None) -> dict:
    return {"set": r["set"], "scene": r["scene"], "inst": str(r["inst"]), "arm": arm, "status": status, "choice": choice, "names": names, "list": lst, "pt": pt, "ct": ct, "usd": usd}
