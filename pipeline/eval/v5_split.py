"""Asset / generator inventory of the synthetic scene sets and the disjointness check for the v5 held-out split.

    python -m eval.v5_split inventory OUT.json LIST.txt [LIST.txt ...]     # lines: tag<TAB>scan_dir  (reads gt.json + ../../specs/<sid>/spec.json)
    python -m eval.v5_split check INV.json --train TAG[,TAG] --held TAG[,TAG] [--forbid-families]   # exit 1 on any violation

Identity keys per item:
  mesh      asset_id (a scanned food model; the only real "objects")
  generator source + food name for procedural items (procedural_piece / topping / leaves), the heap fill is the food name;
            for mesh items also the dish / meal template (spec.meal.name) as a scene-level generator.
Scene variety: dish kind, table surface, HDRI, meal template.
Violations: a held-out mesh asset_id seen in training (always fatal); a held-out procedural (source, name) seen in training
(fatal with --strict-generators); a held-out meal template seen in training (reported, fatal with --strict-templates).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path


def scene_record(scan: Path) -> dict:
    g = json.loads((scan / "gt.json").read_text())
    rec = {"scene": scan.name, "dish": (g.get("container") or {}).get("kind"), "items": []}
    for it in g["items"]:
        rec["items"].append({"asset": it.get("asset_id"), "source": it.get("source"), "name": it.get("name"),
                             "kind": (it.get("shape") or {}).get("kind")})
    sp = scan.parent.parent / "specs" / scan.name / "spec.json"
    if sp.exists():
        s = json.loads(sp.read_text())
        rec["template"] = (s.get("meal") or {}).get("name")
        rec["cuisine"] = (s.get("meal") or {}).get("cuisine")
        rec["hdri"] = Path((s.get("lighting") or {}).get("hdri") or "none").stem
        rec["table"] = Path(((s.get("table") or {}).get("pbr") or {}).get("dir") or "plain").name
        rec["dish_scanned"] = (s.get("container") or {}).get("source")
    rec["noise_profile"] = (g.get("provenance") or {}).get("noise_profile", "legacy")
    return rec


def inventory(lists: list[Path]) -> dict:
    inv: dict[str, list] = {}
    for lst in lists:
        for line in lst.read_text().splitlines():
            if line.strip():
                tag, d = line.split("\t")
                inv.setdefault(tag, []).append(scene_record(Path(d)))
    return inv


def keys(inv: dict, tags: list[str]) -> dict:
    out = {"mesh": Counter(), "proc": Counter(), "template": Counter(), "hdri": Counter(), "table": Counter(), "dish": Counter()}
    for t in tags:
        for sc in inv.get(t, []):
            out["dish"][sc.get("dish")] += 1
            for k in ("template", "hdri", "table"):
                if sc.get(k) and not (k == "template" and sc[k] == "random"):     # "random" is the no-template mode, not a template
                    out[k][sc[k]] += 1
            for it in sc["items"]:
                if it["asset"]:
                    out["mesh"][it["asset"]] += 1
                elif it["source"] and it["source"].startswith("procedural"):
                    out["proc"][f"{it['source']}:{it['name']}"] += 1
    return out


def overlap_report(inv: dict, train: list[str], held: list[str]) -> tuple[str, dict]:
    kt, kh = keys(inv, train), keys(inv, held)
    n_items_h = sum(len(sc["items"]) for t in held for sc in inv.get(t, []))
    res = {}
    lines = [f"train tags {train}: {sum(len(inv.get(t, [])) for t in train)} scenes; held tags {held}: {sum(len(inv.get(t, [])) for t in held)} scenes, {n_items_h} items", ""]
    lines.append("| key type | held-out distinct | in training | overlap | held-out items covered by an overlapping key |")
    lines.append("|---|---|---|---|---|")
    for k in ("mesh", "proc", "template", "hdri", "table", "dish"):
        ov = sorted(set(kh[k]) & set(kt[k]))
        cov = sum(kh[k][x] for x in ov)
        tot = sum(kh[k].values())
        res[k] = {"held": len(kh[k]), "train": len(kt[k]), "overlap": ov, "covered": cov, "total": tot}
        lines.append(f"| {k} | {len(kh[k])} | {len(kt[k])} | {len(ov)} | {cov}/{tot} ({100 * cov / max(tot, 1):.0f}%) |")
    for k in ("mesh", "proc", "template"):
        if res[k]["overlap"]:
            lines.append(f"\noverlapping {k}: " + ", ".join(res[k]["overlap"][:40]) + (" ..." if len(res[k]["overlap"]) > 40 else ""))
    return "\n".join(lines) + "\n", res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("inventory"); a.add_argument("out", type=Path); a.add_argument("lists", nargs="+", type=Path)
    c = sub.add_parser("check"); c.add_argument("inv", type=Path)
    c.add_argument("--train", required=True); c.add_argument("--held", required=True)
    c.add_argument("--strict-generators", action="store_true"); c.add_argument("--strict-templates", action="store_true")
    n = ap.parse_args(argv)
    if n.cmd == "inventory":
        n.out.write_text(json.dumps(inventory(n.lists)))
        return
    inv = json.loads(n.inv.read_text())
    txt, res = overlap_report(inv, n.train.split(","), n.held.split(","))
    print(txt)
    bad = bool(res["mesh"]["overlap"]) or (n.strict_generators and bool(res["proc"]["overlap"])) or (n.strict_templates and bool(res["template"]["overlap"]))
    print("RESULT:", "VIOLATION" if bad else "disjoint (for the strict levels requested)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
