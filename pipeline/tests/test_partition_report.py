"""eval.partition_report on fabricated rung outputs (synth mode: kind pairs, footprint, conservation; reg mode: bit-identity)."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))

from eval import partition_report as PRT  # noqa: E402


def test_synth_and_reg_reports(tmp_path, capsys):
    rows = []
    for s in range(6):
        sc = f"s{s:06d}"
        for i, (src, gt) in enumerate((("nv3d", 100.0), ("procedural_piece", 80.0)), 1):
            rows.append({"scene": sc, "id": i, "ds": "v3", "name": f"x{i}", "source": src, "container": "plate", "gt": gt, "stacked": str(i == 2)})
        for rung, f in (("R2", (0.7, 1.3)), ("R2n", (0.95, 1.05))):
            grouped = rung == "R2n" and s < 4
            items = [{"id": i, "gt_id": i, "name": "x", "volume_ml": gt * k, "partition": {"group": [1, 2], "raw_ml": gt * k / 2} if grouped else None}
                     for (i, gt), k in zip(((1, 100.0), (2, 80.0)), f if rung == "R2" or grouped else (0.7, 1.3))]
            j = {"scene": sc, "items": items, "partition": {"groups": [{"ids": [1, 2], "pile_ml": sum(it["partition"]["raw_ml"] for it in items)}]} if grouped else {"groups": []}}
            (tmp_path / rung).mkdir(exist_ok=True)
            (tmp_path / rung / f"{sc}.json").write_text(json.dumps(j))
    items_csv = tmp_path / "items.csv"
    with open(items_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    PRT.main(["synth", str(tmp_path), "v3", "--items", str(items_csv)])
    out = capsys.readouterr().out
    assert "4 with at least one contact group; 8 items in groups of 12" in out and "(must be 0)" in out
    assert "| rigid+soft | 8 |" in out and "groups where they differ: 0" in out
    assert (tmp_path / "partition_items.csv").exists()

    for d, v in (("c", 10.0), ("n", 10.0), ("m", 11.0)):
        (tmp_path / d / "A" / "orbit").mkdir(parents=True)
        (tmp_path / d / "A" / "orbit" / "k.json").write_text(json.dumps({"key": "k", "result": {"items": [{"id": 1, "volume_ml": v}], "support": {}}}))
    PRT.main(["reg", str(tmp_path / "c"), str(tmp_path / "n")])
    assert "identical 1, different 0" in capsys.readouterr().out
    PRT.main(["reg", str(tmp_path / "c"), str(tmp_path / "m")])
    assert "identical 0, different 1" in capsys.readouterr().out
