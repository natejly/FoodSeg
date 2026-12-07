"""Tests of pipeline/tools/writeup_figs.py (the charts of the writeup kit).

The protection against a mislabelled series is the comparison, not the eye:
* every number a chart plots (docs/writeup/figures/*.data.csv) is looked up again in its
  source file with plain pandas, by the row selector and the column the data file names,
  and must equal it; the reader's name of a series is checked against the internal label
  of the source row by a table written here, independently of the script;
* the colour of a series is one and the same in every chart, the four estimators have four
  different colours, and the colours are the ones fixed in this file;
* the committed data files are what the script would plot now (a source that changed
  without a re-run fails here), the files exist, the PNGs are 15 cm at 300 dpi;
* no internal label and no font outside 8 to 10 pt in any text of any figure;
* the script refuses to run on a source with uncommitted changes (tested on a throw-away
  git repository).
"""
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "pipeline" / "tools"))
import writeup_figs as wf  # noqa: E402

FIGDIR = REPO / "docs" / "writeup" / "figures"

# the colour contract of the kit (a change here is a deliberate change of every chart)
ESTIMATOR_COLOUR = {"shipped gate": "#5E5E5E", "space carving": "#E69F00", "plane closing": "#0072B2",
                    "the blend": "#009E73"}
# the reader's name of an estimator and the internal label of the source tables, written independently
ESTIMATOR_TOKEN = {"shipped gate": "R0", "space carving": "CV", "plane closing": "C2", "the blend": "C1"}
ARM_TOKEN = {"shipped pipeline": "BASE", "capture only": "CAP", "package only": "SEG",
             "frozen configuration 1": "FROZEN1", "frozen configuration 1 with the shipped namer": "NAM8"}
INTERNAL = re.compile(r"\b(R0|CV|C1|C2|T0|T2|HOLD|FROZEN-?1|BASE|CAP|SEG|NAM8|GTM_?T?\d?|ORN_?T?\d?|CONFIRM-?\d|"
                      r"[A-D]_T\d_\w+|rung [BP]|NP|N[0-5]|X[12]|O1p?|O2|FIT|iphone_v2|lidar_v3b)\b")


def _token_in(token: str, text: str) -> bool:
    return re.search(rf"(?<![A-Za-z0-9]){re.escape(token)}(?![A-Za-z0-9])", text.replace("-", "")) is not None


@pytest.fixture(scope="module")
def charts():
    S = wf.Sources()
    return {k: build(S) for k, (build, _) in wf.CHARTS.items()}


def _data_files():
    return sorted(FIGDIR.glob("*.data.csv"))


def test_every_registered_chart_has_its_files(charts):
    assert len(charts) >= 2
    from PIL import Image

    for k, ch in charts.items():
        for ext in ("png", "pdf", "data.csv"):
            assert (FIGDIR / f"{ch.name}.{ext}").is_file(), (k, ext)
        im = Image.open(FIGDIR / f"{ch.name}.png")
        assert im.size[0] == round(wf.WIDTH_IN * wf.DPI), (ch.name, im.size)  # 15 cm column
        dpi = im.info.get("dpi")
        assert dpi is None or abs(dpi[0] - 300) < 1, (ch.name, dpi)
        assert (FIGDIR / f"{ch.name}.pdf").read_bytes()[:4] == b"%PDF"


def test_committed_data_files_are_what_the_script_plots_now(charts):
    for k, ch in charts.items():
        new = pd.DataFrame(ch.rows())
        old = pd.read_csv(FIGDIR / f"{ch.name}.data.csv")
        assert list(new.columns) == list(old.columns), ch.name
        assert len(new) == len(old), ch.name
        for c in new.columns:
            if c == "value":
                np.testing.assert_allclose(new[c].astype(float), old[c].astype(float), rtol=1e-9, atol=1e-12,
                                           equal_nan=True, err_msg=ch.name)
            else:
                assert new[c].fillna("").astype(str).tolist() == old[c].fillna("").astype(str).tolist(), (ch.name, c)


@pytest.mark.parametrize("path", _data_files(), ids=lambda p: p.name)
def test_every_plotted_number_equals_its_source(path):
    d = pd.read_csv(path)
    assert len(d) > 0
    cache = {}
    for r in d.itertuples():
        if r.source_file not in cache:
            cache[r.source_file] = pd.read_csv(REPO / r.source_file)
        src = cache[r.source_file]
        mask = np.ones(len(src), dtype=bool)
        for part in str(r.source_filter).split(";"):
            k, v = part.split("=", 1)
            mask &= (src[k].astype(str) == v).to_numpy()
        assert mask.sum() == 1, (path.name, r.source_file, r.source_filter, int(mask.sum()))
        want = float(src.loc[mask, r.source_col].iloc[0])
        assert np.isclose(float(r.value), want, rtol=1e-9, atol=1e-12, equal_nan=True), \
            (path.name, r.row, r.series, r.quantity, r.value, want)


@pytest.mark.parametrize("path", _data_files(), ids=lambda p: p.name)
def test_series_names_match_the_internal_label_of_the_source_row(path):
    d = pd.read_csv(path)
    for r in d.itertuples():
        where = f"{r.source_filter};{r.source_col}"
        if r.series in ESTIMATOR_TOKEN:
            assert _token_in(ESTIMATOR_TOKEN[r.series], where), (path.name, r.series, where)
            for other, tok in ESTIMATOR_TOKEN.items():
                if other != r.series:
                    assert not _token_in(tok, where), (path.name, r.series, where)
        if r.series in ARM_TOKEN:
            assert _token_in(ARM_TOKEN[r.series], where), (path.name, r.series, where)
            for other, tok in ARM_TOKEN.items():
                if other != r.series:
                    assert not _token_in(tok, where), (path.name, r.series, where)


@pytest.mark.parametrize("path", _data_files(), ids=lambda p: p.name)
def test_interval_columns_are_not_swapped(path):
    d = pd.read_csv(path)
    for (_, _, _), g in d.groupby(["panel", "row", "series"]):
        q = dict(zip(g.quantity, g.value))
        for lo, hi, mid in (("lo", "hi", "value"), ("lo_outer", "hi_outer", "value")):
            if lo in q and hi in q and np.isfinite(q[lo]) and np.isfinite(q[hi]):
                assert q[lo] <= q[hi], (path.name, g.iloc[0].row, g.iloc[0].series)
                if mid in q and np.isfinite(q[mid]):
                    assert q[lo] - 1e-9 <= q[mid] <= q[hi] + 1e-9, (path.name, g.iloc[0].row, g.iloc[0].series, q)


def test_colour_mapping_is_the_same_in_every_chart():
    assert wf.ESTIMATOR_COLOUR == ESTIMATOR_COLOUR
    assert len(set(ESTIMATOR_COLOUR.values())) == 4
    assert not (set(wf.RAMP3) | set(wf.RAMP5)) & set(ESTIMATOR_COLOUR.values())
    seen = {}
    for p in _data_files():
        d = pd.read_csv(p)
        for r in d.drop_duplicates(["series", "colour"]).itertuples():
            seen.setdefault(r.series, set()).add(r.colour)
    for s, cols in seen.items():
        assert len(cols) == 1, (s, cols)  # one colour per series across all charts
    for s, c in ESTIMATOR_COLOUR.items():
        if s in seen:
            assert seen[s] == {c}, (s, seen[s])


def test_check_committed_refuses_a_dirty_source(tmp_path):
    def git(*a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *a], cwd=tmp_path, check=True,
                       capture_output=True)

    git("init", "-q")
    (tmp_path / "a.csv").write_text("x\n1\n")
    git("add", "a.csv")
    git("commit", "-q", "-m", "a")
    wf.check_committed(["a.csv"], repo=tmp_path)  # clean: goes on
    (tmp_path / "a.csv").write_text("x\n2\n")
    with pytest.raises(SystemExit):
        wf.check_committed(["a.csv"], repo=tmp_path)  # modified
    git("checkout", "a.csv")
    (tmp_path / "b.csv").write_text("x\n1\n")
    with pytest.raises(SystemExit):
        wf.check_committed(["a.csv", "b.csv"], repo=tmp_path)  # untracked


def test_texts_of_every_figure_follow_the_rules(charts):
    try:
        import matplotlib.pyplot as plt  # noqa: F401
        from matplotlib.text import Text
    except Exception as e:  # the system matplotlib is broken here (numpy ABI)
        pytest.skip(f"matplotlib unavailable: {type(e).__name__}")
    for k, ch in charts.items():
        fig = wf.CHARTS[k][1](ch)
        try:
            for t in fig.findobj(Text):
                s = t.get_text().strip()
                if not s or not t.get_visible():
                    continue
                assert INTERNAL.search(s) is None, (ch.name, s)
                assert 8 <= t.get_fontsize() <= 10, (ch.name, s, t.get_fontsize())
        finally:
            plt.close(fig)
