"""Offline tests of eval.namer2_open: the REAL eval.name3d_run.Caller2 (request building, call log, resume cache) driven against a fake `openai` module, with a recording subclass for the
order of the stages; no server, no GPU, no network.  The planted crop files carry JSON that tells the fake server how to answer (mode ok / none / junk / fail, which candidate to pick, the free names)."""
import base64
import json
import subprocess
import sys
import threading
import types
from pathlib import Path

import pytest

from eval import name3d_run as NR
from eval import namer2_core as K
from eval import namer2_open as O

PIPE = Path(__file__).resolve().parents[1]
SV, SD = "zqsetval5503", "zqsetdev5503"                      # distinctive set names: they must never reach a prompt
LIST10 = ["apple", "banana", "cherry", "date", "elderberry", "fig", "grape", "honeydew", "kiwi fruit", "lemon"]
LIST30 = LIST10 + [f"extra food {i}" for i in range(20)]
FREE = ["Honeydew Melon", "apples", "kiwi"]                   # "apples" is "apple" of the list after normalisation; the other two are new
SPEC = {
    SV: [("zqscene4471a", "1", 5, {}), ("zqscene4471a", "2", 2, {"mode": "none"}), ("zqscene4471b", "1", 1, {"mode": "junk"}), ("zqscene4471b", "2", 4, {"mode": "fail"})],
    SD: [("zqscene4471c", "1", 5, {}), ("zqscene4471c", "2", 3, {"pick": 2})],
}
NINST = {SV: 4, SD: 2}


# ---------------------------------------------------------------- fixtures
class Server:
    """The fake vLLM server: records every request, answers from the plant of the first image."""

    def __init__(self):
        self.requests, self.fail, self.lock = [], False, threading.Lock()

    def create(self, **kw):
        with self.lock:
            self.requests.append(kw)
        content = kw["messages"][0]["content"]
        imgs = [c for c in content if c["type"] == "image_url"]
        plant = json.loads(base64.b64decode(imgs[0]["image_url"]["url"].split(",", 1)[1]))
        mode = plant.get("mode", "ok")
        if mode == "fail" and self.fail:
            raise RuntimeError("boom 500")
        schema = kw["response_format"]["json_schema"]["schema"]
        if mode == "junk":
            text = "I think it is a pie"
        elif "name" in schema["properties"]:
            enum = schema["properties"]["name"]["enum"]
            text = json.dumps({"name": K.NONE if mode == "none" else enum[min(plant.get("pick", 0), len(enum) - 1)]})
        else:
            free = list(plant.get("free") or FREE) + ["", "", ""]
            text = json.dumps(dict(zip(K.FREE_KEYS, free[:3])))
        usage = types.SimpleNamespace(prompt_tokens=1000 + 10 * len(imgs), completion_tokens=7)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=types.SimpleNamespace(content=text))], usage=usage)


class Rec(NR.Caller2):
    """The real Caller2; records the construction (arm directory of its log) and every batch (tag, number of tasks)."""
    built: list = []
    batches: list = []

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        Rec.built.append(Path(a[2]).parent.name)

    def batch(self, tag, tasks):
        Rec.batches.append((tag, len(tasks)))
        return super().batch(tag, tasks)


def plant_of(url: str) -> dict:
    return json.loads(base64.b64decode(url.split(",", 1)[1]))


def build(tmp_path: Path, spec=SPEC):
    data, roots = tmp_path / "data", {}
    for sname, insts in spec.items():
        root = tmp_path / f"zqroot_{sname}_8812"
        roots[sname] = root
        rows = []
        for scene, inst, ncrops, plant in insts:
            crops = []
            for r in range(ncrops):
                rel = f"{scene}/{inst}_{r}_dim.jpg"
                (root / scene).mkdir(parents=True, exist_ok=True)
                (root / rel).write_bytes(json.dumps({"scene": scene, "inst": inst, "r": r, "marker": sname, **plant}).encode())
                crops.append(rel)
            rows.append({"set": sname, "scene": scene, "inst": inst, "crops": crops, "list10": list(LIST10), "list30": list(LIST30), "a5_name": "apple"})
        K.write_jsonl(data / sname / "instances.jsonl", rows)
    return data, roots


def install_fake(monkeypatch) -> Server:
    """A fake `openai` module whose client talks to a Server, the base URL variable of the job, and the recording Caller2 in place of the real one."""
    server = Server()
    mod = types.ModuleType("openai")
    mod.OpenAI = lambda **kw: types.SimpleNamespace(chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=server.create)))
    monkeypatch.setitem(sys.modules, "openai", mod)
    monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:1/v1")
    monkeypatch.setattr(O, "Caller2", Rec)
    monkeypatch.setattr(Rec, "built", [])
    monkeypatch.setattr(Rec, "batches", [])
    return server


@pytest.fixture
def env(tmp_path, monkeypatch):
    server = install_fake(monkeypatch)
    data, roots = build(tmp_path)
    return types.SimpleNamespace(server=server, data=data, roots=roots, out=tmp_path / "out", tmp=tmp_path)


def crops_arg(roots: dict) -> str:
    return ",".join(f"{s}={p}" for s, p in roots.items())


def run_main(env, arms="X2,N1,X1,N5", sets=None, extra=(), roots=None):
    return O.main(["--data", str(env.data), "--crops-root", crops_arg(roots or env.roots), "--out", str(env.out), "--sets", ",".join(sets or env.roots), "--arms", arms, "--model", "q32", "--workers", "4", *extra])


def recs(env, arm, sname):
    return K.read_jsonl(env.out / arm / f"{sname}.jsonl")


def by_inst(rs):
    return {(x["scene"], x["inst"]): x for x in rs}


def requests_of(env, scene, inst):
    out = []
    for kw in env.server.requests:
        imgs = [c for c in kw["messages"][0]["content"] if c["type"] == "image_url"]
        p = plant_of(imgs[0]["image_url"]["url"])
        if (p["scene"], p["inst"]) == (scene, inst):
            out.append(kw)
    return out


# ---------------------------------------------------------------- order, union, records
def test_arm_order_union_and_records(env, capsys):
    assert run_main(env, arms="N5,X1,N1,X2") == 0                       # the order of --arms does not matter: X2 first, N5 last
    assert [t for t, n in Rec.batches] == [f"{a}/{s}" for a in ("X2", "N1", "X1", "N5") for s in (SV, SD)]
    assert [n for t, n in Rec.batches] == [NINST[s] for a in range(4) for s in (SV, SD)]
    assert Rec.built == ["X2", "N1", "X1", "N5"]                        # one caller, one calls.jsonl per arm
    for a in ("X2", "N1", "X1", "N5"):
        assert (env.out / a / "calls.jsonl").is_file()
    x2, n1, x1, n5 = (by_inst(recs(env, a, SV)) for a in ("X2", "N1", "X1", "N5"))
    # records: fields, statuses, values
    r = x2[("zqscene4471a", "1")]
    assert set(r) == {"set", "scene", "inst", "arm", "status", "choice", "names", "list", "pt", "ct", "usd"} == set(K.out_record({"set": "s", "scene": "x", "inst": 1}, "X2", "ok"))
    assert (r["set"], r["scene"], r["inst"], r["arm"], r["status"]) == (SV, "zqscene4471a", "1", "X2", "ok")
    assert r["names"] == ["honeydew melon", "apples", "kiwi"] and r["choice"] == "honeydew melon" and r["list"] is None and (r["pt"], r["ct"], r["usd"]) == (1050, 7, None)
    assert x2[("zqscene4471b", "1")]["status"] == "bad" and x2[("zqscene4471b", "1")]["names"] == [] and x2[("zqscene4471b", "1")]["choice"] is None
    a1 = n1[("zqscene4471a", "1")]
    assert (a1["status"], a1["choice"], a1["names"], a1["list"], a1["pt"], a1["ct"]) == ("ok", "apple", None, LIST10, 1050, 7)
    assert n1[("zqscene4471a", "2")]["status"] == "none" and n1[("zqscene4471a", "2")]["choice"] is None and n1[("zqscene4471a", "2")]["pt"] == 1020
    assert n1[("zqscene4471b", "1")]["status"] == "bad" and n1[("zqscene4471b", "1")]["pt"] == 1010
    assert by_inst(recs(env, "N1", SD))[("zqscene4471c", "2")]["choice"] == "cherry"
    assert x1[("zqscene4471a", "1")]["list"] == LIST30 and x1[("zqscene4471a", "1")]["choice"] == "apple"
    assert by_inst(recs(env, "X1", SD))[("zqscene4471c", "2")]["choice"] == LIST30[2]
    # N5: the union of the top-10 and X2's names of the SAME instance ("apples" is not added: same as "apple" after normalisation), in answer order
    want = LIST10 + ["honeydew melon", "kiwi"]
    assert n5[("zqscene4471a", "1")]["list"] == want == K.union_list(LIST10, x2[("zqscene4471a", "1")]["names"])
    assert n5[("zqscene4471a", "1")]["choice"] == "apple" and n5[("zqscene4471a", "2")]["list"] == want
    assert n5[("zqscene4471b", "1")]["list"] == LIST10 and n5[("zqscene4471b", "1")]["status"] == "bad"      # X2 gave no name (bad): the list is the top-10, the call is made
    sent = [kw["messages"][0]["content"][-1]["text"] for kw in env.server.requests]
    assert K.chooser_text(5, want) in sent and "; ".join(want + [K.NONE]) in K.chooser_text(5, want)
    # one summary line per (arm, set)
    lines = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("NAMER2_OPEN arm=")]
    assert len(lines) == 8
    assert f"NAMER2_OPEN arm=X2 set={SV} instances=4 ok=3 none=0 bad=1 error=0 pt_mean=1030.0 ct_mean=7.0 seconds=" in lines[0]
    assert f"NAMER2_OPEN arm=N1 set={SV} instances=4 ok=2 none=1 bad=1 error=0" in lines[2]


def test_prompt_is_namer2_core_text_only(env):
    assert run_main(env) == 0
    assert len(env.server.requests) == 4 * 6
    secrets = ["zqscene4471", SV, SD, "zqroot", "8812", str(env.tmp), "instances.jsonl", ".jpg", "_dim", "crops", "a5_name"]
    for kw in env.server.requests:
        assert kw["model"] == "q32" and kw["temperature"] == 0.0 and len(kw["messages"]) == 1 and kw["messages"][0]["role"] == "user"
        assert kw["response_format"]["json_schema"]["strict"] is True and "extra_body" not in kw
        content = kw["messages"][0]["content"]
        n = len(content) - 1
        assert 1 <= n <= 5 and all(c["type"] == "image_url" and c["image_url"]["url"].startswith("data:image/jpeg;base64,") for c in content[:-1]) and content[-1]["type"] == "text"
        schema = kw["response_format"]["json_schema"]["schema"]
        if "name_1" in schema["properties"]:
            assert content[-1]["text"] == K.free_text(n) and schema == K.free_schema()
        else:
            enum = schema["properties"]["name"]["enum"]
            assert enum[-1] == K.NONE and content[-1]["text"] == K.chooser_text(n, enum[:-1]) and schema == K.chooser_schema(enum[:-1])
        for c in content[:-1]:                                               # the image bytes are the file's bytes, nothing re-encoded
            assert plant_of(c["image_url"]["url"])["marker"] in (SV, SD)
        dump = json.dumps({**kw, "messages": [{"role": "user", "content": [{"type": "image"} if c["type"] == "image_url" else c for c in content]}]})
        for s in secrets:
            assert s not in dump, s


def markers(server) -> set:
    return {plant_of(c["image_url"]["url"])["marker"] for kw in server.requests for c in kw["messages"][0]["content"] if c["type"] == "image_url"}


def test_crops_root_mapping_decides_the_images(tmp_path, monkeypatch):
    # two sets with identical relative crop names and different bytes: the --crops-root entry of a set decides which file is read
    server = install_fake(monkeypatch)
    data, roots = build(tmp_path, {"seta": [("s1", "1", 2, {})], "setb": [("s1", "1", 2, {})]})
    for s in roots:
        for p in roots[s].rglob("*.jpg"):
            p.write_bytes(json.dumps({"scene": "s1", "inst": "1", "marker": "ROOT-" + s}).encode())
    e = types.SimpleNamespace(server=server, data=data, roots=roots, out=tmp_path / "out")
    assert run_main(e, arms="X2", sets=["seta"]) == 0
    assert markers(server) == {"ROOT-seta"}
    server.requests.clear()
    assert run_main(e, arms="X2", sets=["setb"]) == 0
    assert markers(server) == {"ROOT-setb"}
    server.requests.clear()
    e.out = tmp_path / "out_swapped"                                           # a fresh call log: the cache key holds the image bytes
    assert run_main(e, arms="X2", sets=["seta"], roots={"seta": roots["setb"], "setb": roots["seta"]}) == 0
    assert markers(server) == {"ROOT-setb"}
    # a requested set without a --crops-root entry is refused before any call
    server.requests.clear()
    assert O.main(["--data", str(data), "--crops-root", f"seta={roots['seta']}", "--out", str(tmp_path / "o3"), "--sets", "seta,setb", "--arms", "X2", "--model", "q32"]) == 2
    assert server.requests == []


def test_at_most_five_images_per_instance(tmp_path, monkeypatch):
    server = install_fake(monkeypatch)
    data, roots = build(tmp_path, {"setc": [("s1", "1", 6, {})]})
    e = types.SimpleNamespace(server=server, data=data, roots=roots, out=tmp_path / "out")
    assert run_main(e, arms="X2,N1") == 0
    for kw in server.requests:
        content = kw["messages"][0]["content"]
        assert len(content) == 6 and [plant_of(c["image_url"]["url"])["r"] for c in content[:-1]] == [0, 1, 2, 3, 4]      # the first five crops, in table order
        assert "These 5 image(s)" in content[-1]["text"]
    assert len(server.requests) == 2


def test_parse_crops_root():
    assert O.parse_crops_root("val=/a/b,dev=/c d/e, sealed = /f=g") == {"val": Path("/a/b"), "dev": Path("/c d/e"), "sealed": Path("/f=g")}
    assert O.parse_crops_root("") == {}
    for bad in ("val", "=/a", "val="):
        with pytest.raises(O.Fatal):
            O.parse_crops_root(bad)


# ---------------------------------------------------------------- resume
def test_second_run_makes_no_call(env, capsys):
    assert run_main(env) == 0
    n_req, n_built = len(env.server.requests), len(Rec.built)
    before = {p: p.read_bytes() for p in env.out.glob("*/*.jsonl")}
    capsys.readouterr()
    assert run_main(env) == 0
    assert len(env.server.requests) == n_req and len(Rec.built) == n_built and len(Rec.batches) == 8       # no call, and not even a caller is built
    assert {p: p.read_bytes() for p in env.out.glob("*/*.jsonl")} == before
    lines = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("NAMER2_OPEN arm=")]
    assert len(lines) == 8 and all(ln.endswith("skipped=1") for ln in lines)


def test_call_log_alone_makes_a_rerun_free(env):
    assert run_main(env) == 0
    n_req = len(env.server.requests)
    before = (env.out / "N1" / f"{SV}.jsonl").read_bytes()
    for s in (SV, SD):
        (env.out / "N1" / f"{s}.jsonl").unlink()
    assert run_main(env) == 0
    assert len(env.server.requests) == n_req                                  # every answer came from OUT/N1/calls.jsonl
    assert Rec.built == ["X2", "N1", "X1", "N5", "N1"]                        # only N1 was redone
    assert (env.out / "N1" / f"{SV}.jsonl").read_bytes() == before


def test_partial_output_is_redone(env):
    rows = O.load_table(env.data, SV)
    K.write_jsonl(env.out / "N1" / f"{SV}.jsonl", [K.out_record(rows[0], "N1", "ok", choice="apple", lst=LIST10, pt=1, ct=1)])          # one of four instances
    assert run_main(env, arms="N1", sets=[SV]) == 0
    assert len(recs(env, "N1", SV)) == 4 and Rec.batches == [(f"N1/{SV}", 4)] and len(env.server.requests) == 4
    # a file with a record for every instance but another list than this run would show is redone too (an N1 file of an older instance table)
    full = recs(env, "N1", SV)
    full[2]["list"] = LIST10[:-1]
    K.write_jsonl(env.out / "N1" / f"{SV}.jsonl", full)
    assert run_main(env, arms="N1", sets=[SV]) == 0
    assert len(Rec.batches) == 2 and recs(env, "N1", SV)[2]["list"] == LIST10 and len(env.server.requests) == 4           # redone, all answers cached


def test_stale_n5_is_redone_when_x2_changes(env):
    assert run_main(env) == 0
    n_req = len(env.server.requests)
    x2 = recs(env, "X2", SV)
    x2[0]["names"] = ["mango"]
    K.write_jsonl(env.out / "X2" / f"{SV}.jsonl", x2)                         # X2's file (still complete) now holds other names for the first instance
    assert run_main(env) == 0
    assert [t for t, n in Rec.batches][-1] == f"N5/{SV}" and len(env.server.requests) == n_req + 1       # only N5 of that one instance is asked again
    assert by_inst(recs(env, "N5", SV))[("zqscene4471a", "1")]["list"] == LIST10 + ["mango"]


def test_failing_call_is_status_error_and_retried_on_the_next_run(env):
    env.server.fail = True
    assert run_main(env) == O.EXIT_ERRORS                                     # files written, exit status says so
    bad = ("zqscene4471b", "2")
    for a in ("X2", "N1", "X1"):
        r = by_inst(recs(env, a, SV))[bad]
        assert (r["status"], r["choice"], r["pt"], r["ct"]) == ("error", None, 0, 0)
    assert by_inst(recs(env, "X2", SV))[bad]["names"] is None
    n5 = by_inst(recs(env, "N5", SV))[bad]
    assert n5["status"] == "error" and n5["list"] is None                     # no X2 names for it: not called
    assert len(requests_of(env, *bad)) == 3                                   # X2, N1, X1 failed on the server; N5 was never sent
    ok = [x for a in ("X2", "N1", "X1", "N5") for s in (SV, SD) for x in recs(env, a, s) if x["status"] != "error"]
    assert len(ok) == 4 * 6 - 4
    env.server.fail = False
    n_req = len(env.server.requests)
    assert run_main(env) == 0
    assert len(env.server.requests) == n_req + 4 and len(requests_of(env, *bad)) == 3 + 4       # the failed instance only: X2, N1, X1, then N5
    for a in ("X2", "N1", "X1", "N5"):
        assert by_inst(recs(env, a, SV))[bad]["status"] == "ok"
    assert by_inst(recs(env, "N5", SV))[bad]["list"] == LIST10 + ["honeydew melon", "kiwi"]


# ---------------------------------------------------------------- inputs and refusals
def test_missing_crop_or_root_fails_before_any_call(env, capsys):
    next(iter((env.roots[SV] / "zqscene4471b").glob("2_3_dim.jpg"))).unlink()
    assert run_main(env) == 2
    err = capsys.readouterr().err
    assert "missing" in err and "2_3_dim.jpg" in err
    assert env.server.requests == [] and Rec.built == [] and not env.out.exists()
    assert run_main(env, roots={SV: env.roots[SV], SD: env.tmp / "no_such_root"}) == 2
    assert "not a directory" in capsys.readouterr().err and env.server.requests == []


def test_n5_needs_x2_names(env, capsys):
    assert run_main(env, arms="N5") == 2
    assert "X2" in capsys.readouterr().err and env.server.requests == []
    assert run_main(env, arms="X2") == 0
    n = len(env.server.requests)
    assert run_main(env, arms="N5") == 0                                       # X2's file of an earlier run is read
    assert len(env.server.requests) == n + 6 and by_inst(recs(env, "N5", SD))[("zqscene4471c", "1")]["list"] == LIST10 + ["honeydew melon", "kiwi"]
    x2 = recs(env, "X2", SV)[:2]                                               # an X2 file that lacks instances is refused, not guessed
    K.write_jsonl(env.out / "X2" / f"{SV}.jsonl", x2)
    (env.out / "N5" / f"{SV}.jsonl").unlink()
    assert run_main(env, arms="N5") == 2 and "no record" in capsys.readouterr().err


def test_api_arms_and_unknown_arms_are_refused(env):
    for arms in ("N2", "N3,N4", "X2,N9"):
        with pytest.raises(SystemExit) as e:
            run_main(env, arms=arms)
        assert e.value.code == 2
    assert env.server.requests == []


def test_limit_is_a_smoke_test_that_a_full_run_completes(env):
    assert run_main(env, extra=["--limit", "1"]) == 0
    assert all(len(recs(env, a, s)) == 1 for a in ("X2", "N1", "X1", "N5") for s in (SV, SD)) and len(env.server.requests) == 8
    assert run_main(env) == 0
    assert all(len(recs(env, a, s)) == NINST[s] for a in ("X2", "N1", "X1", "N5") for s in (SV, SD))
    assert len(env.server.requests) == 8 + 4 * (6 - 2)                          # the first instance of each set came from the call logs


def test_server_url_is_required(env, monkeypatch):
    monkeypatch.delenv("OPENAI_BASE_URL")
    assert run_main(env, arms="X2") == 2 and env.server.requests == []


def test_check_mode(env, capsys):
    argv = ["--check", "--data", str(env.data), "--crops-root", crops_arg(env.roots), "--sets", f"{SV},{SD}"]
    assert O.main(argv) == 0
    out = capsys.readouterr().out
    assert f"NAMER2_OPEN_CHECK set={SV} instances=4 crops=12" in out and out.strip().endswith("NAMER2_OPEN_CHECK ok")
    rows = O.load_table(env.data, SV)
    rows[0]["list10"] = rows[0]["list10"] + [rows[0]["list10"][0]]             # a duplicated candidate would make the enum of the schema invalid
    rows[1]["crops"] = []
    K.write_jsonl(env.data / SV / "instances.jsonl", rows)
    next(iter((env.roots[SD] / "zqscene4471c").glob("1_4_dim.jpg"))).unlink()
    assert O.main(argv) == 2
    out = capsys.readouterr().out
    assert "duplicated candidate" in out and "without a crop" in out and "missing" in out and out.strip().endswith("NAMER2_OPEN_CHECK FAILED")
    assert env.server.requests == []


def test_table_errors(env, capsys):
    rows = O.load_table(env.data, SV)
    K.write_jsonl(env.data / SV / "instances.jsonl", rows + [rows[0]])
    assert run_main(env, arms="X2") == 2 and "twice" in capsys.readouterr().err
    K.write_jsonl(env.data / SV / "instances.jsonl", [{**rows[0], "set": "other"}])
    assert run_main(env, arms="X2") == 2 and "set 'other'" in capsys.readouterr().err
    (env.data / SV / "instances.jsonl").unlink()
    assert run_main(env, arms="X2") == 2 and "no instance table" in capsys.readouterr().err
    assert env.server.requests == []


def test_counts_line(env, capsys):
    assert run_main(env) == 0
    capsys.readouterr()
    assert O.main(["--counts", "--out", str(env.out), "--sets", f"{SV},{SD},nosuch", "--arms", "N1,X2"]) == 0
    line = capsys.readouterr().out.strip()
    assert line == (f"X2/{SV}=4(ok=3,none=0,bad=1,error=0) X2/{SD}=2(ok=2,none=0,bad=0,error=0) X2/nosuch=missing "
                    f"N1/{SV}=4(ok=2,none=1,bad=1,error=0) N1/{SD}=2(ok=2,none=0,bad=0,error=0) N1/nosuch=missing")


def test_imports_stay_light():
    code = f"import sys; sys.path.insert(0, {str(PIPE)!r}); import eval.namer2_open; print('LOADED', sorted(m for m in ('numpy', 'openai', 'foodscan', 'torch', 'PIL', 'scipy', 'cv2') if m in sys.modules))"
    r = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "LOADED []"
