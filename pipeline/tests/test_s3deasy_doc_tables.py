"""tools.s3deasy_doc_tables on the scorer's output for synthetic rows: the rows it keeps, and that the section it renders passes tools.s3deasy_numcheck against the written tables.csv (generator and checker agree)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_rows_synth as SR  # noqa: E402

from eval import s3deasy_score as SC  # noqa: E402
from tools import s3deasy_doc_tables as DT  # noqa: E402
from tools import s3deasy_numcheck as NC  # noqa: E402

ERR = {"S_ext": lambda i, s, m: 0.09, "S_fuse": lambda i, s, m: 0.08, "S_mid": lambda i, s, m: 0.07, "S_hid": lambda i, s, m: 0.10}


def tables(tmp_path) -> pd.DataFrame:
    res = SC.run(SR.make_rows(n_cat=8, per_cat=3, err=ERR), B=100)
    df = SC.flat(res)
    (tmp_path / "results/s3deasy/score").mkdir(parents=True)
    df.to_csv(tmp_path / "results/s3deasy/score/tables.csv", index=False, float_format="%.10g")
    return pd.read_csv(tmp_path / "results/s3deasy/score/tables.csv", low_memory=False)


def test_select_keeps_the_baselines_arms_best_blends_references(tmp_path):
    df = tables(tmp_path)
    sub = DT.select(DT.context(df, "gt", "B", "all46", "all"))
    cfg = list(sub["config"])
    assert cfg[:6] == list(DT.BASE) and set(DT.ARMS) <= set(cfg) and {"S_raw", "f"} <= set(cfg)
    blends = [c for c in cfg if "|w" in c and c.split("|")[0] in DT.ARMS]
    assert len(blends) == 4 and {b.split("|")[0] for b in blends} == set(DT.ARMS)                      # the best blend of each S arm
    for b in blends:                                                                                  # and it is the best of its arm
        arm = b.split("|")[0]
        mine = df[(df["masks"] == "gt") & (df["rung"] == "B") & (df["set"] == "all46") & (df["pop"] == "all") & df["config"].str.startswith(arm + "|w")]
        assert float(mine[mine["config"] == b]["score"].iloc[0]) == float(mine["score"].min())
    extra = DT.select(DT.context(df, "gt", "B", "all46", "all"), ["S_hid|w0.25"])
    assert "S_hid|w0.25" in set(extra["config"])


def test_the_rendered_section_passes_the_number_check(tmp_path):
    df = tables(tmp_path)
    md, facts = DT.render(df, "gt", "B", "all46", "all")
    doc = f"# T\n\n## 3. Section\n\nSources: `results/s3deasy/score/tables.csv`\n\nThe context has {facts['n_ip']} items per sensor in {facts['n_categories']} categories (`results/s3deasy/score/tables.csv`).\n\n{md}\n"
    r = NC.check(doc, r"^## 3\.", None, tmp_path, tmp_path / "results/s3deasy", None)
    assert r["ok"] and r["table_rows"]["checked"] >= 15 and r["table_rows"]["not_found"] == []
    bad = doc.replace("| S_hid | candidate | 10.0", "| S_hid | candidate | 10.1")
    assert bad != doc and not NC.check(bad, r"^## 3\.", None, tmp_path, tmp_path / "results/s3deasy", None)["ok"]
