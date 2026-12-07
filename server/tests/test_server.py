import io
import json
import sqlite3
import time
import zipfile
from pathlib import Path

import pytest

pytest.importorskip("fastapi")                       # the server's own requirements (server/requirements.txt), not installed on every machine
pytest.importorskip("httpx")                         # fastapi.testclient needs it

from fastapi.testclient import TestClient  # noqa: E402

from server.app import create_app  # noqa: E402
from server.runner import ClusterUnavailable, FakeRunner  # noqa: E402

CANNED = Path(__file__).parent / "fixtures" / "canned"


def make_zip(frames=3, saved=None, meta=True, prefix="20261101_120000_scan/", extra=()):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        if meta:
            z.writestr(prefix + "meta.json", json.dumps({"savedFrames": frames if saved is None else saved}))
        for i in range(frames):
            z.writestr(f"{prefix}rgb/{i:06d}.jpg", b"PIXELDATA")
        for name in extra:
            z.writestr(name, b"x")
    return buf.getvalue()


@pytest.fixture
def runner():
    return FakeRunner(canned=CANNED)


@pytest.fixture
def make_client(tmp_path):
    apps = []

    def make(runner, **kw):
        app = create_app(tmp_path, runner, poll_interval=0, **kw)
        apps.append(app)
        return TestClient(app)

    yield make
    for a in apps:
        a.state.stop()


@pytest.fixture
def client(make_client, runner):
    return make_client(runner)


def wait(client, mid, stage, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        m = client.get(f"/meals/{mid}").json()
        if m["stage"] == stage:
            return m
        time.sleep(0.02)
    raise AssertionError(f"stage {m['stage']} != {stage}: {m}")


def upload(client, body=None):
    r = client.put("/meals", content=make_zip() if body is None else body)
    assert r.status_code == 200, r.text
    return r.json()["meal_id"]


def test_upload_to_done(client):
    mid = upload(client)
    m = wait(client, mid, "done")
    assert m["error"] is None and m["job_id"]
    assert len(m["result"]["items"]) == 2
    assert client.get(f"/meals/{mid}/overlay.png").headers["content-type"] == "image/png"
    assert client.get(f"/meals/{mid}/thumb.jpg").headers["content-type"] == "image/jpeg"
    row = client.get("/meals").json()[0]
    assert row["id"] == mid and row["totals"]["kcal"] == 222.0 and row["thumb_url"].endswith("thumb.jpg")


@pytest.mark.parametrize("body,why", [
    (b"not a zip", "zip"),
    (make_zip(meta=False), "meta.json"),
    (make_zip(frames=3, saved=5), "5"),
    (make_zip(extra=["20261101_120000_scan/../../evil.txt"]), "unsafe"),
    (make_zip(extra=["/abs.txt"]), "unsafe"),
])
def test_bad_upload_rejected(client, tmp_path, body, why):
    r = client.put("/meals", content=body)
    assert r.status_code == 400 and why in r.json()["detail"]
    assert client.get("/meals").json() == []
    assert not any((tmp_path / "scans").iterdir())
    assert not (tmp_path.parent / "evil.txt").exists()


def test_cluster_drop_then_retry(client, runner):
    runner.down = True
    mid = upload(client)
    m = wait(client, mid, "failed")
    assert "ssh bouchet" in m["error"] and "Retry" in m["error"]
    runner.down = False
    assert client.post(f"/meals/{mid}/retry").status_code == 200
    wait(client, mid, "done")


def test_pipeline_failure_is_failed_stage(make_client, tmp_path):
    bad = tmp_path / "bad"
    bad.mkdir()
    r = json.loads((CANNED / "result.json").read_text())
    r.update(status="naming_failed", warnings=["the namer is down"])
    (bad / "result.json").write_text(json.dumps(r))
    (bad / "overlay.png").write_bytes((CANNED / "overlay.png").read_bytes())
    c = make_client(FakeRunner(canned=bad))
    m = wait(c, upload(c), "failed")
    assert "the namer is down" in m["error"]


def test_restart_resumes_polling(make_client, runner, tmp_path):
    c1 = make_client(FakeRunner(canned=CANNED))
    mid = upload(c1)
    wait(c1, mid, "done")
    c1.app.state.stop()
    db = sqlite3.connect(tmp_path / "foodscan.db")
    db.execute("update meals set stage='running', job_id='cluster-77' where id=?", (mid,))
    db.commit()
    db.close()
    c2 = make_client(runner)
    wait(c2, mid, "done")
    assert runner.submitted == []
    assert c2.get(f"/meals/{mid}").json()["job_id"] == "cluster-77"


def test_patch_rename_and_delete(client):
    mid = upload(client)
    before = wait(client, mid, "done")["result"]
    r = client.patch(f"/meals/{mid}/items", json={"renames": {"2": "rice"}, "deletes": [1]})
    assert r.status_code == 200
    after = client.get(f"/meals/{mid}").json()
    assert [i["id"] for i in after["result"]["items"]] == [2]
    assert after["result"]["items"][0]["name"] == "rice"
    assert after["result"]["totals"] != before["totals"]
    assert after["original_result"] == before          # original VLM result kept
    client.patch(f"/meals/{mid}/items", json={"renames": {}, "deletes": []})
    assert client.get(f"/meals/{mid}").json()["original_result"] == before   # still the first one


def test_patch_generic_rename_keeps_vlm_kcal(client):
    mid = upload(client)
    before = wait(client, mid, "done")["result"]
    old = next(i for i in before["items"] if i["id"] == 2)
    assert client.patch(f"/meals/{mid}/items", json={"renames": {"2": "vegetable"}, "deletes": []}).status_code == 200
    it = next(i for i in client.get(f"/meals/{mid}").json()["result"]["items"] if i["id"] == 2)
    assert it["name"] == "vegetable" and it["lookup_name"] == old["name"] and it["name_source"] == "vlm_kept_more_specific"
    from foodscan.main import _price                       # canned kcal is a fixture number: compare with the VLM name priced the same way
    ref = dict(old, warnings=list(old["warnings"]))
    _price(ref)
    assert it["vlm_name"] == old["name"] and it["kcal"] == pytest.approx(ref["kcal"]) and it["mass_g"] == pytest.approx(ref["mass_g"])
    assert client.patch(f"/meals/{mid}/items", json={"renames": {"2": "steak"}, "deletes": []}).status_code == 200   # a specific name still wins
    it = next(i for i in client.get(f"/meals/{mid}").json()["result"]["items"] if i["id"] == 2)
    assert it["name"] == it["lookup_name"] == "steak" and it["name_source"] == "user" and it["kcal"] != old["kcal"]


def test_dashboard_daily_totals(client, runner, tmp_path):
    a, b = upload(client), upload(client)
    runner.down = False
    wait(client, a, "done"); wait(client, b, "done")
    runner.down = True
    c = upload(client)
    wait(client, c, "failed")
    d = client.get("/dashboard?days=7").json()
    assert len(d) == 1 and d[0]["meals"] == 2 and d[0]["kcal"] == 444.0
    assert set(d[0]) == {"date", "kcal", "protein_g", "carb_g", "fat_g", "meals"}


def test_delete(client, tmp_path):
    mid = upload(client)
    wait(client, mid, "done")
    assert client.delete(f"/meals/{mid}").status_code == 200
    assert client.get(f"/meals/{mid}").status_code == 404
    assert client.get("/meals").json() == []


def test_health_reports_bouchet(client, runner):
    assert client.get("/health").json()["bouchet"] is True
    runner.down = True
    h = client.get("/health").json()
    assert h["ok"] is True and h["bouchet"] is False and "ssh bouchet" in h["detail"]


def test_drop_during_poll_retry_resumes_same_job(client, runner):
    runner.drop_polls = 1
    mid = upload(client)
    m = wait(client, mid, "failed")
    assert "ssh bouchet" in m["error"]
    job = m["job_id"]
    assert job
    assert client.post(f"/meals/{mid}/retry").status_code == 200
    m = wait(client, mid, "done")
    assert m["job_id"] == job and runner.submitted == [mid]


def test_retry_after_naming_failed_resubmits(client, runner):
    orig, calls = runner.fetch, []

    def fetch(mid, dest):
        orig(mid, dest)
        calls.append(1)
        if len(calls) == 1:
            p = Path(dest) / "result.json"
            r = json.loads(p.read_text())
            r["status"], r["warnings"] = "naming_failed", ["vLLM down"]
            p.write_text(json.dumps(r))

    runner.fetch = fetch
    mid = upload(client)
    m = wait(client, mid, "failed")
    assert m["job_id"] is None
    assert client.post(f"/meals/{mid}/retry").status_code == 200
    wait(client, mid, "done")
    assert runner.submitted == [mid, mid]


def test_retry_after_missing_result_resubmits(client, runner):
    orig, calls = runner.fetch, []

    def fetch(mid, dest):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("result.json missing")
        orig(mid, dest)

    runner.fetch = fetch
    runner.log_tail = lambda job: "CUDA out of memory"
    mid = upload(client)
    m = wait(client, mid, "failed")
    assert m["job_id"] is None and "CUDA out of memory" in m["error"]
    assert client.post(f"/meals/{mid}/retry").status_code == 200
    wait(client, mid, "done")
    assert runner.submitted == [mid, mid]


def test_oversized_zip_rejected(client, tmp_path, monkeypatch):
    monkeypatch.setattr("server.app.MAX_UNZIPPED_BYTES", 10)
    r = client.put("/meals", content=make_zip())
    assert r.status_code == 400 and "too large" in r.json()["detail"]
    assert client.get("/meals").json() == []
    assert not any((tmp_path / "scans").iterdir())


def test_corrupt_member_rejected(client, tmp_path):
    body = bytearray(make_zip())
    i = body.index(b"PIXELDATA")
    body[i] ^= 0xFF
    r = client.put("/meals", content=bytes(body))
    assert r.status_code == 400 and "corrupt" in r.json()["detail"]
    assert client.get("/meals").json() == []
    assert not any((tmp_path / "scans").iterdir())


# ---- BouchetRunner (subprocess.run stubbed; no cluster) ----
import subprocess
from types import SimpleNamespace

from server.runner import BouchetRunner


def stub(monkeypatch, handler):
    calls = []

    def run(cmd, **kw):
        assert kw.get("timeout"), "every subprocess needs a timeout"
        calls.append(cmd)
        r = handler(cmd)
        if isinstance(r, Exception):
            raise r
        return SimpleNamespace(returncode=r[0], stdout=r[1], stderr=r[2] if len(r) > 2 else "")
    monkeypatch.setattr(subprocess, "run", run)
    return calls


@pytest.mark.parametrize("out,want", [("  PENDING \n", "queued"), ("RUNNING", "running"), ("COMPLETED", "done"), ("", "queued"),
                                      ("FAILED", "failed"), ("TIMEOUT", "failed"), ("CANCELLED+", "failed")])
def test_bouchet_poll_mapping(monkeypatch, out, want):
    stub(monkeypatch, lambda c: (0, out))
    assert BouchetRunner().poll("42") == want


def test_bouchet_poll_failed_keeps_log_tail(monkeypatch):
    stub(monkeypatch, lambda c: (0, "FAILED") if "sacct" in c[-1] else (0, "FATAL: boom\n"))
    r = BouchetRunner()
    assert r.poll("42") == "failed" and "boom" in r.failure["42"]


def test_bouchet_submit_parsable(monkeypatch, tmp_path):
    calls = stub(monkeypatch, lambda c: (0, "12345;bouchet\n") if "sbatch" in c[-1] else (0, ""))
    assert BouchetRunner().submit("m1", tmp_path) == "12345"
    assert any(c[0] == "rsync" for c in calls) and calls[0][:5] == ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8"]


def test_bouchet_ssh_failures_raise(monkeypatch, tmp_path):
    stub(monkeypatch, lambda c: subprocess.TimeoutExpired(c, 1))
    with pytest.raises(ClusterUnavailable, match="ssh bouchet"):
        BouchetRunner().poll("1")
    stub(monkeypatch, lambda c: (255, "", "Permission denied"))
    with pytest.raises(ClusterUnavailable, match="ssh bouchet"):
        BouchetRunner().submit("m", tmp_path)
    alive, msg = BouchetRunner().alive()
    assert not alive and "ssh bouchet" in msg


def test_appledouble_entries_ignored(client, tmp_path):
    prefix = "20261101_120000_scan/"
    extra = [f"{prefix}rgb/._{i:06d}.jpg" for i in range(3)] + [f"{prefix}.DS_Store", f"{prefix}rgb/.DS_Store"]
    r = client.put("/meals", content=make_zip(extra=extra))
    assert r.status_code == 200
    mid = r.json()["meal_id"]
    files = [p.name for p in (tmp_path / "scans" / mid).rglob("*") if p.is_file()]
    assert files and not any(n.startswith("._") or n == ".DS_Store" for n in files)


def test_bouchet_fetch_missing_files_not_unavailable(monkeypatch, tmp_path):
    stub(monkeypatch, lambda c: (23, "", "no such file"))
    with pytest.raises(RuntimeError, match="missing"):
        BouchetRunner().fetch("m", tmp_path)


def test_set_result_rolls_back_on_error(tmp_path):
    from server.db import DB
    db = DB(tmp_path / "t.db")
    db.add_meal("m")
    db.set_result("m", {"totals": {"kcal": 5}, "items": [{"id": 1, "name": "rice"}]})
    with pytest.raises(KeyError):
        db.set_result("m", {"totals": {"kcal": 9}, "items": [{"name": "bad"}]})
    db.q("select 1", write=True)      # any later commit must not persist the half-written result
    assert db.get("m")["kcal"] == 5
    assert [r["name"] for r in db.q("select name from items where meal_id='m'")] == ["rice"]


def test_bouchet_submit_missing_scan_dir(monkeypatch, tmp_path):
    calls = stub(monkeypatch, lambda c: (0, "1;b\n"))
    with pytest.raises(FileNotFoundError, match="scan files are gone"):
        BouchetRunner().submit("m", tmp_path / "nope")
    assert not calls


def test_gpt_assist_needs_server_allow_and_explicit_consent(make_client, runner, tmp_path):
    saved = lambda mid: json.loads((tmp_path / "scans" / mid / "meta.json").read_text())      # noqa: E731
    z = make_zip()
    off = make_client(runner)                                              # server default: assist not allowed
    assert off.put("/meals?gpt_assist=true&consent_gpt=true", content=z).status_code == 400
    plain = off.put("/meals", content=z).json()["meal_id"]
    assert "gptAssist" not in saved(plain) and "consentGpt" not in saved(plain)
    on = make_client(runner, gpt_assist_allowed=True)
    r = on.put("/meals?gpt_assist=true", content=z)                        # allowed, but no explicit consent: refused, nothing stored
    assert r.status_code == 400 and "consent" in r.json()["detail"]
    assert "gptAssist" not in saved(on.put("/meals", content=z).json()["meal_id"])
    mid = on.put("/meals?gpt_assist=true&consent_gpt=true", content=z).json()["meal_id"]
    assert saved(mid)["gptAssist"] is True and saved(mid)["consentGpt"] is True and saved(mid)["savedFrames"] == 3
