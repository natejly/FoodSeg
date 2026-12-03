"""Markdown tables of the open-asset index (what docs/OPEN_ASSETS.md quotes): foods, dishes, environments, rejects.

    cd pipeline && python -m eval.openassets_report --index $S/openassets/index/assets_open.jsonl --out report.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def tab(rows: list[list], head: list[str]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    recs = [json.loads(l) for l in Path(a.index).read_text().splitlines() if l.strip()]
    out = []
    by: dict[str, list[int]] = {}
    for r in recs:
        b = by.setdefault(f"{r['pool_kind']}/{r['pool']}", [0, 0])
        b[0] += 1
        b[1] += bool(r["open_ok"])
    out.append("### Counts (index records; accepted = `open_ok`)\n\n" + tab([[k, v[0], v[1], v[0] - v[1]] for k, v in sorted(by.items())],
                                                                               ["pool_kind/pool", "records", "accepted", "rejected"]))
    foods = [r for r in recs if r["pool_kind"] == "asset"]
    rows = []
    for r in foods:
        if r.get("volume_ml") is None:
            rows.append([r["id"].replace("polyhaven_", ""), r["category"], "-", "-", "-", "-", "-", "-", "-", "REJECT: " + str(r["open_reason"])])
            continue
        sz, cc = r["size_check"], r.get("colour_check") or {}
        rows.append([r["id"].replace("polyhaven_", ""), r["category"], "x".join(f"{x * 100:.1f}" for x in r["extent_m"]),
                     f"{r['volume_ml']:.0f}", f"{r['closure']}/{r['bodies']}",
                     f"{sz['verdict']} ({sz['max_dim_cm']} vs {sz['range_cm']})", f"{r['density_g_ml']:.2f}" + ("" if r["density_hit"] else " (default)"),
                     f"{r.get('foodscan_density_g_ml', float('nan')):.2f} (c{r.get('foodscan_conf', 0):.1f})",
                     f"{cc.get('verdict', 'n/a')} {cc.get('hue_shift_deg', '')}", ("ok" if r["open_ok"] else "REJECT: " + str(r["open_reason"]))
                     + (" [size flag]" if r.get("size_flag") and r["open_ok"] else "")])
    out.append("### Foods (Poly Haven, CC0). Scale = published scale, never rescaled; `mass_source: density_table`\n\n"
               + tab(rows, ["id", "category", "extent cm (Z up)", "volume mL", "closure/bodies", "size check (cm)", "density used g/mL (generator table)",
                            "foodscan table g/mL", "render colour check (hue shift deg)", "status"]))
    dishes = [r for r in recs if r["pool_kind"] == "dish"]
    rows = []
    for r in dishes:
        if "rim_inner_diameter_mm" not in r:
            rows.append([r["id"]] + ["-"] * 10 + ["REJECT: " + str(r["open_reason"])])
            continue
        pt = r.get("placement_test_generic_pieces") or {}
        po = r.get("placement_test_open_foods") or {}
        rows.append([r["id"], r["kind"], r["outer_diameter_mm"], f"{r['rim_inner_diameter_mm']} {r['rim_diameter_range_mm']}", r["depth_mm"], r["height_mm"],
                     r["capacity_ml"], f"{r['symmetry']} (p95 {r['cont_p95_mm']} / C4 {r['c4_p95_mm']} / C2 {r['c2_p95_mm']} mm)",
                     f"{'yes' if r['interior_clean'] else 'NO'} ({r['closure']}, cov {r['interior_coverage']})",
                     f"{r['container_fit']['fit_rms_mm']} / {r['container_fit']['fit_max_mm']}",
                     f"{pt.get('placed_mean', '-'):.1f} of {pt.get('picked_mean', '-'):.1f}; open foods {po.get('placed_mean', 0):.1f} of {po.get('picked_mean', 0):.1f}" if pt else "-",
                     "ok" if r["open_ok"] else "REJECT: " + str(r["open_reason"])])
    out.append("### Dishes (rim = inner edge of the crest, per azimuth ray; mm)\n\n"
               + tab(rows, ["id", "kind", "outer Ø", "rim inner Ø [min,max]", "depth", "height", "capacity mL", "rotational symmetry", "interior clean",
                            "container fit rms/max mm", "placement test (6 seeds, mean pieces placed of picked)", "status"]))
    env = [r for r in recs if r["pool_kind"] in ("hdri", "table")]
    rows = [[r["pool_kind"], r["id"], ("ok" if r["open_ok"] else "REJECT: " + str(r["open_reason"]))] for r in env if not r["open_ok"]]
    out.append("### HDRIs and tabletop textures\n\n"
               f"HDRIs accepted {sum(r['open_ok'] for r in env if r['pool_kind'] == 'hdri')} of {sum(r['pool_kind'] == 'hdri' for r in env)}; "
               f"textures accepted {sum(r['open_ok'] for r in env if r['pool_kind'] == 'table')} of {sum(r['pool_kind'] == 'table' for r in env)}.\n\n"
               + (tab(rows, ["kind", "id", "status"]) if rows else "No environment rejects.") + "\n\nTextures with a default (unverified) tile size: "
               + ", ".join(r["id"] for r in env if r["pool_kind"] == "table" and "default" in str(r.get("tile_m_source"))))
    Path(a.out).write_text("\n\n".join(out) + "\n")
    print("\n\n".join(out))


if __name__ == "__main__":
    main()
