"""scripts/real_session/run_session.sh and the amendment A5 row (region identity): the annotation is copied with the sheets at submission, the reference-frame label maps of the annotated scans are fetched
after the chain over the same fake ssh form, the row is scored after the registered tables and labelled POST HOC / refused when the order of annotation and pipeline run cannot be shown.  FAKE cluster
(see test_realsession_run_session.py); synthetic frames, label maps and run files."""
from __future__ import annotations

import csv
import json
import shutil
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_idmatch as I  # noqa: E402
from test_realsession_idmatch import LM, _write_frames  # noqa: E402
from test_realsession_idmatch_fallback import blob, write_lift  # noqa: E402
from test_realsession_run_session import SCRIPT, Fake  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("rsync") is None or not SCRIPT.exists(), reason="rsync or the script is not available")

ELEV = [50, 60, 70, 65, 55, 45, 62, 58, 61, 59, 66, 67]          # twelve frames; the steepest of the first ten is frame 2
REF = 2
ARMS = {"FROZEN1": "guided", "CAP": "guided", "SEG": "free", "BASE": "free"}


@pytest.fixture
def fake(tmp_path):
    return Fake(tmp_path)


def a5_scans(fake: Fake) -> list[str]:
    """valid frames.jsonl (192 x 144 images) in every scan folder of the fake session"""
    folders = [s["scan_folder"] for s in csv.DictReader(fake.sp.open())]
    for f in folders:
        _write_frames(fake.scans / f, ELEV)
    return folders


def a5_regions(fake: Fake, path: Path | None = None, swap: bool = False) -> Path:
    """one point per food and scan: food a at (40, 40), food b at (140, 100) (swap: the other way round); items P01a, P01b ... as the fake session's sheets name them"""
    rows = []
    for s in csv.DictReader(fake.sp.open()):
        pid = s["plate_id"]
        a, b = ((140.0, 100.0), (40.0, 40.0)) if swap else ((40.0, 40.0), (140.0, 100.0))
        for item, (x, y) in ((f"{pid}a", a), (f"{pid}b", b)):
            rows.append(dict(scan_folder=s["scan_folder"], item_id=item, frame=REF, x=x, y=y, rank=0))
    return I.write_regions(path or fake.session / "regions.csv", rows)


def a5_chain(fake: Fake) -> None:
    """what the chain leaves: DONE and the result files (items with ids 1 and 2 and their mask ids), and the saved label maps of the reference frame of every scan and arm in the automatic root"""
    fake.finish_chain()
    for root in ("root", "root_m"):
        for f in (fake.remote / "fetch" / root / "runs").glob("*/real/*.json"):
            r = json.loads(f.read_text())
            for j, it in enumerate(r["items"], start=1):
                it["id"], it["mask_ids"] = j, [j]
            f.write_text(json.dumps(r))
    for arm, mode in ARMS.items():
        for f in (fake.remote / "fetch" / "root" / "runs" / arm / "real").glob("*.json"):
            d = fake.remote / "root" / "runs" / arm / "real" / f"{f.stem}.masks"
            d.mkdir(parents=True, exist_ok=True)
            Image.fromarray(LM).save(d / f"{REF:06d}.png")


def test_the_annotation_is_copied_at_submission_its_label_maps_are_fetched_and_the_row_is_scored(fake):
    folders = a5_scans(fake)
    a5_regions(fake)
    fake.markers()
    fake.a3("FROZEN1", "masks-first")
    p = fake.run("--no-wait", "--gpu-shards", "2", check=0)
    out = fake.session / "out"
    assert "A5 region annotation" in p.stdout and "48 valid scan(s) with a valid annotation, 0 without" in p.stdout
    assert (out / "chain" / "submitted_sheets" / "regions.csv").read_bytes() == (fake.session / "regions.csv").read_bytes()
    a5_chain(fake)
    p = fake.run(check=0, RS_TEST_BOOT="40")
    assert "step 8b (A5): fetched 96 of 96 reference-frame label maps" in p.stdout
    assert (out / "refmasks" / "root" / "runs" / "FROZEN1" / "real" / f"{folders[0]}.masks" / f"{REF:06d}.png").is_file() and len(list((out / "refmasks").rglob("*.png"))) == 96
    md = (out / "results" / "SUMMARY.md").read_text()
    assert "P1 under region identity (amendment A5" in md and "POST HOC" not in md and "REFUSED" not in md and "| frozen / masks-first | PRIMARY |" in md
    summ = json.loads((out / "results" / "idmatch" / "summary.json").read_text())
    assert summ["annotation_state"]["state"] == "ok" and summ["n_annotated"] == 48 and summ["refused"] == {}
    k = summ["combinations"]["frozen / masks-first"]["counts"]["guided"]
    assert (k["scans"], k["foods"], k["matched"], k["missing"], k["ambiguous"], k["cells_differ"]) == (36, 72, 72, 0, 0, 0)       # the names are right and the clicks are on the right items: both matchers agree
    assert len(list(csv.DictReader((out / "results" / "idmatch" / "cells.csv").open()))) == 4 * 96
    assert (out / "results" / "tables_region" / "frozen" / "masks-first" / "tables.md").exists()
    # the next run needs no new fetch
    p2 = fake.run(check=0, RS_TEST_BOOT="40")
    assert "reference-frame label maps are already in" in p2.stdout


def test_swapped_clicks_make_the_row_differ_and_the_registered_files_do_not_depend_on_regions(fake, tmp_path):
    """Two identical sessions, one with regions.csv (clicks swapped: food a on the item the names call b), one without: every registered file is byte-identical, and the row counts every cell as different."""
    (tmp_path / "b").mkdir()
    other = Fake(tmp_path / "b")
    for f in (fake, other):
        a5_scans(f)
        f.markers()
        f.a3("FROZEN1", "masks-first")
    a5_regions(fake, swap=True)
    for f in (fake, other):
        f.run("--no-wait", "--gpu-shards", "2", check=0)
        a5_chain(f)
        f.run(check=0, RS_TEST_BOOT="40")
    r1, r2 = fake.session / "out" / "results", other.session / "out" / "results"
    registered = sorted(str(x.relative_to(r1)) for x in list((r1 / "tables").rglob("*")) + [r1 / n for n in ("per_scan_log.csv", "per_scan_log.md", "per_item_all.csv", "failed_scans.md")] if x.is_file())
    assert len(registered) >= 8
    for rel in registered:
        assert (r1 / rel).read_bytes() == (r2 / rel).read_bytes(), rel
    def registered_part(sess):                                                                               # the summary before the added section, without the line that names the session's own log path
        return [ln for ln in (sess / "SUMMARY.md").read_text().split("\n## P1 under region identity")[0].splitlines() if not ln.startswith("Decision log read")]
    assert registered_part(r1) == registered_part(r2) and len(registered_part(r1)) > 20
    summ = json.loads((r1 / "idmatch" / "summary.json").read_text())
    k = summ["combinations"]["frozen / masks-first"]["counts"]["guided"]
    assert summ["annotation_state"]["state"] == "ok" and (k["foods"], k["matched"], k["cells_differ"], k["swaps"], k["one_sided"]) == (72, 72, 72, 72, 0)
    assert summ["combinations"]["frozen / masks-first"]["difference"]["est"] is not None


def test_a_session_without_regions_runs_and_says_the_row_is_not_produced(fake):
    a5_scans(fake)
    fake.markers()
    fake.a3("FROZEN1", "masks-first")
    p = fake.run("--no-wait", "--gpu-shards", "2", check=0)
    assert "WARNING (A5): no" in p.stdout and "will NOT be produced" in p.stdout and not (fake.session / "out" / "chain" / "submitted_sheets" / "regions.csv").exists()
    a5_chain(fake)
    fake.run(check=0, RS_TEST_BOOT="40")
    out = fake.session / "out"
    md = (out / "results" / "SUMMARY.md").read_text()
    assert "NOT PRODUCED" in md and "regions.csv" in md and not (out / "refmasks").exists() and not (out / "results" / "idmatch").exists()
    assert (out / "results" / "tables" / "frozen" / "masks-first" / "tables.md").exists()


def test_an_annotation_made_after_submission_is_labelled_post_hoc(fake):
    a5_scans(fake)
    fake.markers()
    fake.a3("FROZEN1", "masks-first")
    fake.run("--no-wait", "--gpu-shards", "2", check=0)
    a5_regions(fake)                                                                                         # made after the pipeline was submitted
    a5_chain(fake)
    fake.run(check=0, RS_TEST_BOOT="40")
    md = (fake.session / "out" / "results" / "SUMMARY.md").read_text()
    assert "POST HOC" in md and "did not exist when the chain was submitted" in md and "| frozen / masks-first | PRIMARY |" in md
    assert json.loads((fake.session / "out" / "results" / "idmatch" / "summary.json").read_text())["annotation_state"]["state"] == "post_hoc"


def test_an_annotation_changed_after_submission_is_refused_but_the_registered_tables_are_written(fake):
    a5_scans(fake)
    a5_regions(fake)
    fake.markers()
    fake.a3("FROZEN1", "masks-first")
    fake.run("--no-wait", "--gpu-shards", "2", check=0)
    a5_regions(fake, swap=True)                                                                              # changed after the pipeline was submitted
    a5_chain(fake)
    fake.run(check=0, RS_TEST_BOOT="40")
    out = fake.session / "out" / "results"
    md = (out / "SUMMARY.md").read_text()
    assert "REFUSED" in md and "differs from the copy taken at submission" in md and not (out / "idmatch" / "cells.csv").exists()
    assert (out / "tables" / "frozen" / "masks-first" / "tables.md").exists() and (out / "failed_scans.md").exists()


def test_missing_label_maps_are_said_in_the_row_and_never_stop_scoring(fake):
    a5_scans(fake)
    a5_regions(fake)
    fake.markers()
    fake.a3("FROZEN1", "masks-first")
    fake.run("--no-wait", "--gpu-shards", "2", check=0)
    a5_chain(fake)
    shutil.rmtree(fake.remote / "root" / "runs")                                                             # the masks are gone on the cluster: the tar finds nothing
    p = fake.run(check=0, RS_TEST_BOOT="40")
    out = fake.session / "out"
    assert "step 8b (A5)" in p.stdout
    summ = json.loads((out / "results" / "idmatch" / "summary.json").read_text())
    assert len(summ["combinations"]["frozen / masks-first"]["excluded"]) == 48 and "no label map" in next(iter(summ["combinations"]["frozen / masks-first"]["excluded"].values()))
    assert (out / "results" / "tables" / "frozen" / "masks-first" / "tables.md").exists()


def test_scans_without_a_valid_annotation_are_listed_at_submission_and_in_the_row(fake):
    folders = a5_scans(fake)
    reg = a5_regions(fake)
    rows, _ = I.read_regions(reg)
    I.write_regions(reg, [r for r in rows if r["scan_folder"] != folders[0]])
    fake.markers()
    fake.a3("FROZEN1", "masks-first")
    p = fake.run("--no-wait", "--gpu-shards", "2", check=0)
    assert "47 valid scan(s) with a valid annotation, 1 without" in p.stdout and folders[0] in p.stdout
    a5_chain(fake)
    fake.run(check=0, RS_TEST_BOOT="40")
    md = (fake.session / "out" / "results" / "SUMMARY.md").read_text()
    assert "47 scan(s) with a valid annotation, 1 refused" in md and folders[0] in md


def test_a_failing_label_map_fetch_is_a_warning_and_scoring_goes_on(fake):
    """The ssh form works for everything except the tar of the label maps (a dead control master at that moment): step 8b warns, never stops, and the row says that no scan has a label map."""
    a5_scans(fake)
    a5_regions(fake)
    fake.markers()
    fake.a3("FROZEN1", "masks-first")
    fake.run("--no-wait", "--gpu-shards", "2", check=0)
    a5_chain(fake)
    ssh = fake.tmp / "fake_ssh"
    ssh.write_text(ssh.read_text().replace('exec bash -c "$*"', 'case "$*" in *ignore-failed-read*) echo "ssh: simulated failure" >&2; exit 255;; esac\nexec bash -c "$*"'))
    p = fake.run(check=0, RS_TEST_BOOT="40")
    out = fake.session / "out"
    assert "WARNING (A5): the reference-frame label maps could not be fetched" in p.stdout and "RS_TEST_BOOT=40" in p.stdout
    assert not list((out / "refmasks").rglob("*.png"))
    summ = json.loads((out / "results" / "idmatch" / "summary.json").read_text())
    assert len(summ["combinations"]["frozen / masks-first"]["excluded"]) == 48 and (out / "results" / "tables" / "frozen" / "masks-first" / "tables.md").exists()


def a52_setup(fake: Fake):
    """The first scan has food b clicked on the background (no item mask there, so A5 calls it missing); the chain leaves lift files whose points of item 2 project around that click."""
    folders = a5_scans(fake)
    reg = a5_regions(fake)
    rows, _ = I.read_regions(reg)
    for r in rows:
        if r["scan_folder"] == folders[0] and r["item_id"].endswith("b"):
            r["x"], r["y"] = 100.0, 20.0
    I.write_regions(reg, rows)
    fake.markers()
    fake.a3("FROZEN1", "masks-first")
    fake.run("--no-wait", "--gpu-shards", "2", check=0)
    a5_chain(fake)
    cam = I.read_frame_camera(fake.scans / folders[0] / "frames.jsonl", REF)
    for root in ("root", "root_m"):
        for arm in ("FROZEN1", "CAP", "SEG", "BASE"):
            for f in folders:
                d = fake.remote / root / "runs" / arm / "real"
                if (d / f"{f}.masks").exists() or (fake.remote / "fetch" / root / "runs" / arm / "real" / f"{f}.json").exists():
                    write_lift(d / f"{f}.lift.npz", cam, {1: blob(40, 40, 100), 2: blob(100, 20, 100, seed=2)})
    return folders


def test_the_lift_files_of_the_runs_with_a_missing_food_are_fetched_and_the_fallback_is_scored(fake):
    folders = a52_setup(fake)
    p = fake.run(check=0, RS_TEST_BOOT="40")
    out = fake.session / "out"
    assert "step 8b (A5): fetched 96 of 96 reference-frame label maps" in p.stdout
    assert "step 8b (A5.2): fetched 4 of 4 lift files" in p.stdout                                     # only the first scan, two pipelines x two orders: the other 47 scans have no missing food
    got = sorted(str(f.relative_to(out / "refmasks")) for f in (out / "refmasks").rglob("*.npz"))
    assert got == sorted(f"{root}/runs/{arm}/real/{folders[0]}.lift.npz" for root in ("root", "root_m") for arm in ("FROZEN1", "CAP"))
    summ = json.loads((out / "results" / "idmatch" / "summary.json").read_text())
    for comb in ("frozen / automatic", "frozen / masks-first", "shipped / automatic", "shipped / masks-first"):
        f = summ["combinations"][comb]["fallback"]
        assert (f["foods_missing_under_a5"], f["assigned"], f["ambiguous"], f["stays_missing"]) == (1, 1, 0, 0), comb
    k = summ["combinations"]["frozen / masks-first"]["counts"]["guided"]
    assert (k["foods"], k["matched"], k["missing"], k["mask_missing"], k["by_projection"]) == (72, 72, 0, 1, 1)
    md = (out / "results" / "SUMMARY.md").read_text()
    assert "Fallback for a click that no item mask contains (amendment A5.2" in md and "1 assigned by projection" in md
    fb = list(csv.DictReader((out / "results" / "idmatch" / "fallback.csv").open()))
    assert len(fb) == 4 and {r["status"] for r in fb} == {"assigned"} and {r["scan_folder"] for r in fb} == {folders[0]}
    p2 = fake.run(check=0, RS_TEST_BOOT="40")                                                           # the next run needs no new fetch
    assert "reference-frame label maps are already in" in p2.stdout and "lift files are already in" in p2.stdout


def test_a_failing_lift_fetch_is_a_warning_the_label_maps_stay_and_scoring_goes_on(fake):
    a52_setup(fake)
    ssh = fake.tmp / "fake_ssh"
    ssh.write_text(ssh.read_text().replace('exec bash -c "$*"', 'case "$*" in *ignore-failed-read*) n=$(cat "$FAKE_STATE/tarcount" 2>/dev/null || echo 0); n=$((n + 1)); echo $n > "$FAKE_STATE/tarcount"; '
                                           'if [ $n -ge 2 ]; then echo "ssh: simulated failure" >&2; exit 255; fi;; esac\nexec bash -c "$*"'))
    p = fake.run(check=0, RS_TEST_BOOT="40")
    out = fake.session / "out"
    assert "step 8b (A5): fetched 96 of 96 reference-frame label maps" in p.stdout and "WARNING (A5.2): the lift files could not be fetched" in p.stdout
    assert not list((out / "refmasks").rglob("*.npz")) and len(list((out / "refmasks").rglob("*.png"))) == 96
    summ = json.loads((out / "results" / "idmatch" / "summary.json").read_text())
    f = summ["combinations"]["frozen / automatic"]["fallback"]
    assert (f["foods_missing_under_a5"], f["assigned"], f["stays_missing"]) == (1, 0, 1) and "no lift file" in next(iter(f["not_applicable_scans"].values()))
    assert (out / "results" / "tables" / "frozen" / "masks-first" / "tables.md").exists()


def test_a_session_without_a_missing_food_fetches_no_lift_file(fake):
    a5_scans(fake)
    a5_regions(fake)
    fake.markers()
    fake.a3("FROZEN1", "masks-first")
    fake.run("--no-wait", "--gpu-shards", "2", check=0)
    a5_chain(fake)
    p = fake.run(check=0, RS_TEST_BOOT="40")
    assert "step 8b (A5.2): no lift files to fetch" in p.stdout and not list((fake.session / "out" / "refmasks").rglob("*.npz"))
