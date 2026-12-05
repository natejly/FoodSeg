"""eval.mfa_gate: gate-path read-outs from the per-item table for PAR (track MAIN/mf3d-arms).  Synthetic rows only."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import mfa_gate as G  # noqa: E402

COLS = ["scene", "category", "arm", "role", "found", "pred_kind", "gate_used", "pred_volume_ml", "volume_envelope_ml", "mass_volume_ml", "solid_ml_in_mass_rule", "mass_vol_over_reported", "solid_over_reported", "mass_vol_is_envelope"]


def row(scene, arm, role, kind, path, pv, env, mv, sv, flag=0):
    ok = pv not in ("", None)
    return {"scene": scene, "category": "c", "arm": arm, "role": role, "found": 1 if ok else 0, "pred_kind": kind, "gate_used": path, "pred_volume_ml": pv, "volume_envelope_ml": env, "mass_volume_ml": mv,
            "solid_ml_in_mass_rule": sv, "mass_vol_over_reported": (mv / pv) if ok and mv != "" else "", "solid_over_reported": (sv / pv) if ok and sv != "" else "", "mass_vol_is_envelope": flag}


ROWS = [
    row("s1", "BASE", "scored", "single", "carve", 100.0, "", 128.0, 100.0),                 # carve, single: the rule takes 1.28 x carved, the density meets the carved volume
    row("s2", "BASE", "scored", "pile", "carve", 50.0, "", 50.0, 50.0),
    row("s3", "BASE", "scored", "single", "plane_closing", 90.0, 128.0, 128.0, 100.0, 1),     # plane closing, single: the RAW envelope; the density meets envelope / 1.28
    row("s3", "BASE", "extra", "single", "plane_closing", 10.0, 20.0, 20.0, 15.625, 1),
    row("s4", "BASE", "scored", "single", "carve", "", "", "", ""),                           # a missed item: no volumes
    row("s1", "CAP", "scored", "single", "carve", 100.0, "", 128.0, 100.0),
    row("s3", "CAP", "scored", "single", "plane_closing", 110.0, 128.0, 128.0, 100.0, 1),
]


def write(tmp: Path, rows, cols=COLS) -> Path:
    p = tmp / "t.csv"
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    return p


def test_counts_per_arm_and_role(tmp_path):
    c = G.counts(G.read_rows(write(tmp_path, ROWS)))
    assert c["by_arm"]["BASE"]["scored"] == {"carve": 3, "plane_closing": 1} and c["by_arm"]["BASE"]["extra"] == {"plane_closing": 1}
    assert c["by_arm"]["CAP"]["scored"] == {"carve": 1, "plane_closing": 1} and c["total"] == {"carve": 4, "plane_closing": 3}


def test_ratios_by_path_and_kind_skip_missed_items_and_recompute(tmp_path):
    r = G.ratios(G.read_rows(write(tmp_path, ROWS)))
    carve_single = r["by_path"]["carve"]["single"]
    assert carve_single["n"] == 2 and carve_single["mass_vol_over_reported"]["median"] == pytest.approx(1.28) and carve_single["solid_over_reported"]["median"] == pytest.approx(1.0)
    assert r["by_path"]["carve"]["pile"]["mass_vol_over_reported"]["median"] == pytest.approx(1.0)
    pc = r["by_path"]["plane_closing"]["all"]
    assert pc["n"] == 3 and pc["mass_vol_over_reported"]["min"] == pytest.approx(128 / 110) and pc["mass_vol_over_reported"]["max"] == pytest.approx(2.0)
    assert pc["solid_over_reported"]["median"] == pytest.approx(100 / 90) and pc["solid_over_reported"]["min"] == pytest.approx(100 / 110)
    assert r["by_path"]["carve"]["all"]["n"] == 3                                            # the missed item (no reported volume) is not counted
    assert r["recomputation_mismatches"] == {"mass_vol_over_reported": 0, "solid_over_reported": 0, "envelope_flag": 0, "rows_used": 6}


def test_recomputation_flags_a_wrong_column_and_a_false_envelope_flag(tmp_path):
    rows = [dict(x) for x in ROWS]
    rows[0]["mass_vol_over_reported"] = 9.0                                                   # wrong ratio in the table
    rows[2]["volume_envelope_ml"] = 999.0                                                     # flagged as the envelope but is not
    r = G.ratios(G.read_rows(write(tmp_path, rows)))
    assert r["recomputation_mismatches"]["mass_vol_over_reported"] == 1 and r["recomputation_mismatches"]["envelope_flag"] == 1


def test_main_writes_both_files_and_refuses_a_truth_column(tmp_path):
    p = write(tmp_path, ROWS)
    G.main(["readout", "--table", str(p), "--out", str(tmp_path / "gate_readout")])
    j = json.loads((tmp_path / "gate_readout.json").read_text())
    assert j["n_rows"] == 7 and len(j["plane_rows"]) == 3 and "(a) Items per gate path" in (tmp_path / "gate_readout.md").read_text()
    p2 = write(tmp_path, [{**x, "true_mass_g": 1.0} for x in ROWS], COLS + ["true_mass_g"])
    with pytest.raises(SystemExit, match="truth column"):
        G.main(["readout", "--table", str(p2), "--out", str(tmp_path / "x")])
