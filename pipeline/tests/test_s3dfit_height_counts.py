"""Tests of tools/s3dfit_height_counts.py (track MAIN/s3dfit, stage 1f part B, docs/S3D_FIT_METHODS.md 4.4): the counts file is what the tool computes from the committed files of the height read-out, the
independent recomputation of the height tables finds no difference, and it does find a changed cell and a shifted interval end (two deliberate defects).  Synthetic data only."""
import shutil
from pathlib import Path

import pandas as pd

from tools import s3dfit_height_counts as C

ROOT = Path(__file__).resolve().parents[2]
H = ROOT / "results/s3dfit/synth/height"
T = ROOT / "results/s3dfit/synth/tables_A_height"


def _copy_tables(dst: Path) -> Path:
    dst.mkdir()
    for pat in ("h_*.csv", "L_*.csv"):
        for f in T.glob(pat):
            shutil.copy(f, dst / f.name)
    return dst


def test_counts_file_is_reproduced():
    c = C.counts(H)
    committed = pd.read_csv(H / "height_counts.csv").iloc[0].to_dict()
    assert {k: int(v) for k, v in c.items()} == {k: int(v) for k, v in committed.items()}
    assert c["tasks"] == c["tasks_completed"] == c["parts_rc0"] == c["scenes"] == 70 and c["failed_main_rows"] == 0
    assert c["main_rows"] == 70 * 90 and c["rows"] == 70 * 141 and c["cells"] == 17 and c["cells_R2"] == 11


def test_height_tables_are_recomputed_independently(tmp_path):
    res = C.verify(H, _copy_tables(tmp_path / "tables_A_height"))
    assert res["exact"]["compared"] > 700 and res["exact"]["failed"] == 0
    assert res["intervals"]["compared"] == 51 and res["intervals"]["failed"] == 0


def test_a_changed_cell_and_a_shifted_interval_end_are_found(tmp_path):
    t = _copy_tables(tmp_path / "tables_A_height")
    df = pd.read_csv(t / "h_ratio_cell.csv")
    df.loc[3, "R1"] += 1e-6                                                      # deliberate defect 1: one median moved
    df.to_csv(t / "h_ratio_cell.csv", index=False)
    nb = pd.read_csv(t / "h_ratio_noise_band.csv")
    nb.loc[nb.index[nb.fit == "R1"][0], "hi"] += 0.05                            # deliberate defect 2: one interval end moved far outside the bootstrap
    nb.to_csv(t / "h_ratio_noise_band.csv", index=False)
    res = C.verify(H, t)
    assert res["exact"]["failed"] == 1
    assert res["intervals"]["failed"] >= 1
