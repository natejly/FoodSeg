"""freeze / score-once logic on toy feature dirs.  Run: cd pipeline; python -m pytest synth_learn/tests/test_final.py -q"""
import json
from dataclasses import asdict

import numpy as np
import pytest

from synth_learn import final
from synth_learn.model import Spec
from synth_learn.tests.test_model import toy


def write_dir(path, df):
    path.mkdir(parents=True)
    d = df.copy()
    d["harness_ok"] = 1
    d["lbl_asset_id"] = d["asset"].replace("", np.nan)
    d["v_r0_ml"] = d["v_r2_ml"] * 0.9
    d["n_neighbours"] = d["n_neighbours"].astype(float)
    d.drop(columns=["asset"]).to_csv(path / "features.csv", index=False)
    np.savez(path / "grids.npz", scene_id=d["scene_id"].to_numpy().astype(str), item_id=d["item_id"].to_numpy(), grids=np.zeros((len(d), 10, 64, 64), np.float16))


def test_freeze_then_score_once(tmp_path):
    write_dir(tmp_path / "tr", toy(60, 0))
    write_dir(tmp_path / "ho", toy(15, 5))
    sel = {n: {**asdict(Spec(base="v_r2_ml", use_class=uc, drop_amodal=True, n_iter=30)), } for n, uc in (("best_clean", True), ("best_noclass", False))}
    (tmp_path / "sel.json").write_text(json.dumps(sel))
    with pytest.raises(SystemExit):                                                        # scoring before freezing is refused
        final.score(tmp_path / "fz", {"ho": str(tmp_path / "ho")}, tmp_path / "out", B=20)
    final.freeze([str(tmp_path / "tr")], tmp_path / "sel.json", tmp_path / "fz")
    info = json.loads((tmp_path / "fz" / "FROZEN.json").read_text())
    assert set(info["models"]) == {"model", "model_noclass"} and len(info["models"]["model"]["sha256"]) == 64
    with pytest.raises(AssertionError):                                                    # cannot overwrite a frozen dir
        final.freeze([str(tmp_path / "tr")], tmp_path / "sel.json", tmp_path / "fz")
    final.score(tmp_path / "fz", {"ho": str(tmp_path / "ho")}, tmp_path / "out", B=20)
    assert (tmp_path / "out" / "ho" / "table.csv").exists() and (tmp_path / "out" / "looks" / "ho.done").exists()
    t = (tmp_path / "out" / "ho" / "table.csv").read_text()
    assert "geom_full_stack_R4" in t and "learned_model_noclass" in t
    (tmp_path / "out" / "ho" / "table.csv").unlink()
    final.score(tmp_path / "fz", {"ho": str(tmp_path / "ho")}, tmp_path / "out", B=20)    # second time: refused, nothing rewritten
    assert not (tmp_path / "out" / "ho" / "table.csv").exists()
    log = [json.loads(x) for x in (tmp_path / "out" / "looks.log").read_text().splitlines()]
    assert [bool(x.get("refused")) for x in log] == [False, True]
    final.score(tmp_path / "fz", {"ho": str(tmp_path / "ho")}, tmp_path / "out", force=True, B=20)
    assert (tmp_path / "out" / "ho" / "table.csv").exists() and json.loads((tmp_path / "out" / "looks.log").read_text().splitlines()[-1])["look_number"] == 2
