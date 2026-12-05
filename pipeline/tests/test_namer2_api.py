"""namer2_api: the paid arms N2 / N3 / N4 of track MAIN/namer2, offline.  Every test uses a FAKE key and a FAKE HTTP opener; an autouse guard makes a real network call
(urllib.request.urlopen) and a read of the real key file impossible.  The data are a synthetic namer2 tree (instances, crops, plan) in a temporary directory.  The one exception is the
opt-in scan at the end (NAMER2_REAL_KEY_SCAN=1): it reads the real key into memory to look for it in the files of the track; it is skipped otherwise."""
import base64
import csv
import hashlib
import io
import json
import os
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import name_judge as NJ  # noqa: E402
from eval import namer2_api as API  # noqa: E402
from eval import namer2_core as K  # noqa: E402
from eval import namer2_data as D  # noqa: E402
from tools import kcalpath_llm as L  # noqa: E402

REAL_KEY_FILE = NJ.KEY_FILE                                     # captured before the autouse guard replaces it: only the opt-in scan at the end of this file ever uses it
FAKE_KEY = "sk-proj-Zq7rT2xLm9KpV4wB8nYc3HdF6sGj1AeU"        # 40 characters
SLEEPS: list = []


def key_windows(key=FAKE_KEY, w=12):
    return [key[i:i + w] for i in range(len(key) - w + 1)]


assert len(FAKE_KEY) == 40


@pytest.fixture(autouse=True)
def guard(monkeypatch, tmp_path):
    """No real network, no real key file, no real sleeping."""
    def boom(*a, **k):
        raise AssertionError("a real network call was attempted")
    monkeypatch.setattr(urllib.request, "urlopen", boom)
    monkeypatch.setattr(NJ, "KEY_FILE", str(tmp_path / "no_such_key.env"))
    SLEEPS.clear()
    monkeypatch.setattr(time, "sleep", lambda s: SLEEPS.append(s))


# ------------------------------------------------------------------------------------------------------------------ fake HTTP API
class FakeResp:
    def __init__(self, body):
        self.b = json.dumps(body).encode()

    def read(self):
        return self.b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def responses_body(text, inp=1000, out=150, model="gpt-6.1-terra"):
    return {"model": model, "status": "completed", "output": [{"type": "message", "content": [{"type": "output_text", "text": text}]}],
            "usage": {"input_tokens": inp, "output_tokens": out, "input_tokens_details": {"cached_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 60}}}


class FakeAPI:
    """Answers a Responses request.  Chooser (the schema has `name`): `chooser(cands, key)` -> a name (default: the first candidate).  Free: `free(key)` -> three names.
    `hook(body, key)` may raise (an API failure) or return a raw text that replaces the answer.  Detail 'high' requests report `usage_high` input tokens."""

    def __init__(self, world=None, chooser=None, free=None, hook=None, usage=(1000, 150), usage_high=(3000, 150)):
        self.world, self.chooser, self.free, self.hook, self.usage, self.usage_high = world, chooser, free, hook, usage, usage_high
        self.bodies, self.auth, self.lock = [], [], threading.Lock()

    def __call__(self, req, timeout=0):
        body = json.loads(req.data)
        with self.lock:
            self.bodies.append(body)
            self.auth.append(req.get_header("Authorization"))
        key = self.world.key_of(body) if self.world else None
        parts = body["input"][0]["content"]
        inp, out = self.usage_high if any(p.get("detail") == "high" for p in parts) else self.usage
        if self.hook:
            r = self.hook(body, key)
            if isinstance(r, str):
                return FakeResp(responses_body(r, inp, out))
        props = body["text"]["format"]["schema"]["properties"]
        if "name" in props:
            cands = props["name"]["enum"]
            text = json.dumps({"name": self.chooser(cands, key) if self.chooser else cands[0]})
        else:
            names = self.free(key) if self.free else ["alpha food", "beta food", "gamma food"]
            text = json.dumps(dict(zip(K.FREE_KEYS, names)))
        return FakeResp(responses_body(text, inp, out))


def http_error(url, code, msg="boom"):
    return urllib.error.HTTPError(url, code, "err", {}, io.BytesIO(json.dumps({"error": {"message": msg}}).encode()))


# ------------------------------------------------------------------------------------------------------------------ synthetic namer2 tree
def make_jpeg(path, color, size=(96, 96), **kw):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, color).save(path, "JPEG", quality=95, **kw)


class World:
    """sets = {set: {scene: n_instances}}: every instance has five crops of its own colour, ten candidates, and a row in plan_api.jsonl (in the order given)."""

    def __init__(self, root: Path, sets: dict, size=96):
        self.root, self.cache, self.rows, self.plan, self._first = root, root / "llm_cache", {}, [], {}
        i, order = 0, 0
        for sname, plates in sets.items():
            rows = []
            for scene, n in plates.items():
                for inst in range(1, n + 1):
                    crops = []
                    for r in range(5):
                        rel = f"{scene}/{inst}_{r}_dim.jpg"
                        make_jpeg(root / "data" / sname / "crops" / rel, self.color(i, r), (size, size))
                        crops.append(rel)
                    row = dict(set=sname, scene=scene, inst=str(inst), crops=crops, list10=[f"food {scene} {inst} {j}" for j in range(10)],
                               list30=[f"food {scene} {inst} {j}" for j in range(30)], a5_name=f"food {scene} {inst} 0")
                    rows.append(row)
                    self.rows[(sname, scene, str(inst))] = row
                    self.plan.append(dict(set=sname, scene=scene, inst=str(inst), tier=sname, plate_order=order))
                    key = (sname, scene, str(inst))
                    self._first[L.sha(base64.b64encode(API.prepare_crop(root / "data" / sname / "crops" / crops[0])).decode())] = key
                    i += 1
                order += 1
            K.write_jsonl(root / "data" / sname / "instances.jsonl", rows)
        K.write_jsonl(root / "data" / "plan_api.jsonl", self.plan)

    @staticmethod
    def color(i, r):
        return (20 + (i * 37) % 200, 30 + (i * 53) % 190, 40 + 25 * r)

    def key_of(self, body):
        url = body["input"][0]["content"][0]["image_url"]
        return self._first.get(L.sha(url.split(",", 1)[1]))

    def out(self, arm, sname="val"):
        return API.load_out(arm, sname)

    def crop(self, key, r=0):
        return self.root / "data" / key[0] / "crops" / self.rows[key]["crops"][r]


SPEC = {"val": {"sA": 3, "sB": 2}, "dev": {"sC": 2}}
N_INST = 7


@pytest.fixture()
def world(tmp_path, monkeypatch):
    root = tmp_path / "nm2"
    w = World(root, SPEC)
    monkeypatch.setattr(API, "NM2", root)
    pj = tmp_path / "project_spend.json"
    pj.write_text(json.dumps({"project_total_usd": 5.412042}))
    monkeypatch.setattr(API, "PROJECT_SPEND", pj)
    return w


def run(args, api=None, key=FAKE_KEY):
    return API.main(list(args), opener=api, key=key)


def out_files(w):
    return [p for p in w.root.rglob("*") if p.is_file() and p.suffix != ".jpg"]


def assert_no_key(w, extra=""):
    wins = key_windows()
    assert FAKE_KEY not in extra and not any(x in extra for x in wins)
    for p in out_files(w):
        t = p.read_text(errors="ignore")
        assert FAKE_KEY not in t and not any(x in t for x in wins), p


# ------------------------------------------------------------------------------------------------------------------ images
def test_prepare_crop_size_jpeg_lanczos_no_metadata(tmp_path):
    p = tmp_path / "a.jpg"
    rng = np.random.default_rng(0)
    noise = rng.integers(0, 256, (896, 896, 3), dtype=np.uint8)
    Image.fromarray(noise).save(p, "JPEG", quality=95, comment=b"PLANTED-comment-string")
    b = API.prepare_crop(p)
    im = Image.open(io.BytesIO(b))
    assert b[:2] == b"\xff\xd8" and im.format == "JPEG" and im.mode == "RGB" and im.size == (512, 512)
    assert b"PLANTED" not in b and "comment" not in im.info and "exif" not in im.info          # nothing of the source file's metadata is carried over
    assert im.quantization[0][0] == 3                                                           # libjpeg quality 90 (quality 95 gives 2, 75 gives 8)
    assert API.prepare_crop(p) == b                                                             # deterministic: the cache key hashes these bytes
    ref = Image.open(p).convert("RGB")
    lan = np.asarray(ref.resize((512, 512), API.LANCZOS), dtype=float)
    near = np.asarray(ref.resize((512, 512), getattr(Image, 'Resampling', Image).NEAREST), dtype=float)
    got = np.asarray(im, dtype=float)
    assert np.abs(got - lan).mean() < np.abs(got - near).mean() / 2                             # Lanczos, not nearest (JPEG noise aside)


def test_prepared_bytes_are_stable_across_pillow_versions(tmp_path):
    """The cache key hashes the prepared bytes: a Pillow / libjpeg change that altered them would silently re-pay every cached request.  Pinned on a deterministic synthetic crop
    (lossless PNG source); the same digest under Pillow 9.0.1 (what `python3 -I` imports) and 12.3.0 (user site, what pytest imports)."""
    w, h = 300, 220
    data = bytes((x * 7 + y * 13 + c * 59 + (x * y) % 31) % 256 for y in range(h) for x in range(w) for c in range(3))
    p = tmp_path / "fp.png"
    Image.frombytes("RGB", (w, h), data).save(p)
    b = API.prepare_crop(p)
    assert (len(b), hashlib.sha256(b).hexdigest()) == (110460, "43cfbaf45d1159d546a8cb46f4fb583248911c2e2e2c8280d958b17186fb5fa6"), "image preparation changed: cached requests would no longer hit"


@pytest.mark.parametrize("src,want", [((896, 600), (512, 343)), ((300, 600), (256, 512)), ((800, 400), (512, 256)), ((100, 60), (512, 307)), ((512, 512), (512, 512))])
def test_prepare_crop_longer_side_is_512(tmp_path, src, want):
    p = tmp_path / "c.jpg"
    make_jpeg(p, (10, 200, 30), src)
    assert Image.open(io.BytesIO(API.prepare_crop(p))).size == want


def test_prepare_crop_accepts_alpha_and_palette_files(tmp_path):
    for mode, name in (("RGBA", "a.png"), ("P", "p.png"), ("L", "l.png")):
        p = tmp_path / name
        Image.new(mode, (64, 48)).save(p)
        im = Image.open(io.BytesIO(API.prepare_crop(p)))
        assert im.mode == "RGB" and im.size == (512, 384)


# ------------------------------------------------------------------------------------------------------------------ prompts and messages
def test_message_is_the_crops_then_the_prompt_text_of_namer2_core(world):
    row = world.rows[("val", "sA", "1")]
    c = API.build_call(row, "N2")
    content = c["messages"][0]["content"]
    assert [b["type"] for b in content] == ["image"] * 5 + ["text"] and len(c["messages"]) == 1 and c["messages"][0]["role"] == "user"
    assert content[-1]["text"] == K.instance_task(row, "choose", row["list10"])[0] and c["schema"] == K.chooser_schema(row["list10"])
    assert content[-1]["text"].endswith("Answer with JSON only: {\"name\": str}") and "none of these" in content[-1]["text"].split("Candidates:")[1]
    assert all(set(b) == {"type", "source"} and set(b["source"]) == {"type", "media_type", "data"} for b in content[:-1])        # no `_path`, nothing but the bytes
    assert [base64.b64decode(b["source"]["data"]) for b in content[:-1]] == [API.prepare_crop(world.crop(("val", "sA", "1"), r)) for r in range(5)]
    c3 = API.build_call(row, "N3")
    assert c3["cands"] is None and c3["messages"][0]["content"][-1]["text"] == K.instance_task(row, "free", None)[0] and c3["schema"] == K.free_schema()
    c4 = API.build_call(row, "N4", ["beta food", "gamma food"])
    assert c4["cands"] == row["list10"] + ["beta food", "gamma food"] and c4["schema"] == K.chooser_schema(c4["cands"])
    with pytest.raises(ValueError):
        API.build_call(row, "N1")                                                                  # not a paid arm


def test_fewer_than_five_crops_and_more_than_five(world):
    row = dict(world.rows[("val", "sA", "1")])
    row["crops"] = row["crops"][:3]
    c = API.build_call(row, "N2")
    assert [b["type"] for b in c["messages"][0]["content"]] == ["image"] * 3 + ["text"] and "These 3 image(s)" in c["messages"][0]["content"][-1]["text"]
    row["crops"] = world.rows[("val", "sA", "1")]["crops"] * 2                                      # 10 names: only five are sent, and the text says five
    c = API.build_call(row, "N2")
    assert [b["type"] for b in c["messages"][0]["content"]] == ["image"] * 5 + ["text"] and "These 5 image(s)" in c["messages"][0]["content"][-1]["text"]
    row["crops"] = []
    with pytest.raises(ValueError):
        API.build_call(row, "N2")


def test_candidates_are_unique_and_never_hold_the_none_entry():
    assert API.clean_cands(["a", "b", "a", "none of these", "", "c"]) == ["a", "b", "c"]


def test_planted_strings_never_reach_the_request(tmp_path, monkeypatch):
    """A planted instance whose scene id, set name, crop paths, true name, family, A5 name are distinctive: none of them is in the request that goes out, the crop FILE NAMES are
    not sent either (only image bytes), and the same holds for the message builder and the saved cache entry's request."""
    root = tmp_path / "nm2"
    monkeypatch.setattr(API, "NM2", root)
    sname, scene = "zzset-PLANTED", "s_PLANTED-scene_4242"
    crops = [f"{scene}/9_{r}_dim.jpg" for r in range(5)]
    for r, c in enumerate(crops):
        make_jpeg(root / "data" / sname / "crops" / c, (30 + 40 * r, 90, 160), (128, 128), comment=f"PLANTED-comment {scene}".encode())
    row = dict(set=sname, scene=scene, inst="9", crops=crops, list10=["kiwi", "apple", "toast"], list30=["kiwi"] * 3, a5_name="PLANTED_a5-name",
               true_name="PLANTED_true-name", gid="PLANTED_gid-7", family="PLANTED_family", kind="PLANTED_kind")
    planted = [scene, sname, "PLANTED", "_dim", ".jpg", "9_0", "true-name", str(tmp_path), "s_PLANTED"]
    api = FakeAPI()
    client, _ = API.make_client(opener=api, key=FAKE_KEY, cache_dir=root / "llm_cache")
    for arm, free in (("N2", None), ("N3", None), ("N4", ["beta food", "gamma food"])):
        call = API.build_call(row, arm, free)
        built = json.dumps([call["schema"], [{k: v for k, v in b.items() if k != "source"} for b in call["messages"][0]["content"]]])
        out = API.process_item(client, arm, dict(row=row, free_names=free))
        assert out["rec"]["status"] in ("ok", "none") and out["err"] is None
        payload = json.dumps(api.bodies[-1])
        for s in planted:
            assert s not in payload and s not in built, (arm, s)
        assert FAKE_KEY not in payload and api.auth[-1] == f"Bearer {FAKE_KEY}"
        parts = api.bodies[-1]["input"][0]["content"]
        assert [p["type"] for p in parts] == ["input_image"] * 5 + ["input_text"]
        for p in parts[:5]:                                                                         # the sent bytes carry no metadata of the source files either
            assert b"PLANTED" not in base64.b64decode(p["image_url"].split(",", 1)[1])
    for f in (root / "llm_cache").rglob("*.json"):
        req = json.dumps(json.loads(f.read_text())["request"])
        for s in planted:
            assert s not in req, (f.name, s)


# ------------------------------------------------------------------------------------------------------------------ the request on the wire and in the cache
def one_call(world, arm="N2", key=("val", "sA", "1"), api=None, free=None, detail="low", cache_dir=None):
    api = api or FakeAPI(world)
    client, be = API.make_client(detail, opener=api, key=FAKE_KEY, cache_dir=cache_dir or world.cache)
    out = API.process_item(client, arm, dict(row=world.rows[key], free_names=free))
    return api, client, be, out


def test_request_on_the_wire(world):
    api, _, _, out = one_call(world)
    b = api.bodies[0]
    assert set(b) == {"model", "input", "max_output_tokens", "store", "reasoning", "text"}                       # no instructions, no include, no temperature
    assert b["model"] == "gpt-6.1-terra" and b["reasoning"] == {"effort": "low"} and b["store"] is False and b["max_output_tokens"] == 2000 and "temperature" not in b
    fmt = b["text"]["format"]
    row = world.rows[("val", "sA", "1")]
    assert fmt["type"] == "json_schema" and fmt["strict"] is True and fmt["schema"] == K.chooser_schema(row["list10"])
    assert fmt["schema"]["properties"]["name"]["enum"][-1] == "none of these" and len(fmt["schema"]["properties"]["name"]["enum"]) == 11
    assert len(b["input"]) == 1 and b["input"][0]["role"] == "user"
    parts = b["input"][0]["content"]
    assert [p["type"] for p in parts] == ["input_image"] * 5 + ["input_text"] and parts[-1]["text"] == K.instance_task(row, "choose", row["list10"])[0]
    for r, p in enumerate(parts[:5]):
        assert set(p) == {"type", "image_url", "detail"} and p["detail"] == "low" and p["image_url"].startswith("data:image/jpeg;base64,")
        jpeg = base64.b64decode(p["image_url"].split(",", 1)[1])
        assert jpeg == API.prepare_crop(world.crop(("val", "sA", "1"), r)) and Image.open(io.BytesIO(jpeg)).size == (512, 512)
    assert api.auth == [f"Bearer {FAKE_KEY}"] and FAKE_KEY not in json.dumps(b)
    assert out["rec"]["status"] == "ok" and out["rec"]["choice"] == row["list10"][0] and out["cached"] is False


def test_free_request_has_the_free_schema_and_no_candidates(world):
    api, _, _, out = one_call(world, "N3")
    b = api.bodies[0]
    assert b["text"]["format"]["schema"] == K.free_schema() and b["text"]["format"]["strict"] is True
    assert b["input"][0]["content"][-1]["text"] == K.free_text(5) and "Candidates" not in json.dumps(b)
    assert out["rec"]["status"] == "ok" and out["rec"]["names"] == ["alpha food", "beta food", "gamma food"] and out["rec"]["choice"] is None and out["rec"]["list"] is None


def test_cached_request_holds_image_hashes_not_bytes_and_no_key(world):
    api, _, _, _ = one_call(world)
    files = [f for f in world.cache.rglob("*.json")]
    assert len(files) == 1
    text = files[0].read_text()
    rec = json.loads(text)
    imgs = [p for p in rec["request"]["input"][0]["content"] if p["type"] == "image"]
    want = [L.sha(base64.b64encode(API.prepare_crop(world.crop(("val", "sA", "1"), r))).decode()) for r in range(5)]
    assert len(imgs) == 5 and [p["source"]["data_sha256"] for p in imgs] == want
    assert all(set(p["source"]) == {"type", "media_type", "detail", "data_sha256"} and p["source"]["detail"] == "low" for p in imgs)      # the saved request says `low` and holds a hash
    msgs = rec["request"]["messages"][0]["content"]
    assert [m["source"]["data_sha256"] for m in msgs if m["type"] == "image"] == want and all("data" not in m["source"] for m in msgs if m["type"] == "image")
    assert "data:image" not in text and not re.search(r"[A-Za-z0-9+/=]{100,}", text)                           # no image bytes (a hash is 64 hex characters)
    for r in range(5):
        assert base64.b64encode(API.prepare_crop(world.crop(("val", "sA", "1"), r))).decode()[:60] not in text
    assert FAKE_KEY not in text and not any(w in text for w in key_windows())
    assert str(world.root) not in text and ".jpg" not in text and "_path" not in text
    assert rec["meta"]["detail"] == "low" and rec["meta"]["backend"] == "openai-responses-namer2-v1" and rec["meta"]["store"] is False
    assert rec["tag"] == "nm2:N2:val:sA:1"
    assert_no_key(world)


def test_cache_key_hashes_the_prepared_bytes_and_detail_is_a_separate_entry(world):
    key = ("val", "sA", "1")
    api, client, _, _ = one_call(world)
    one_call(world, api=api)
    assert len(api.bodies) == 1                                                                    # same request: served from the cache
    # same pixels, a different file (other comment): the prepared bytes are the same -> still a hit
    make_jpeg(world.crop(key, 0), World.color(0, 0), (96, 96), comment=b"another comment")
    one_call(world, api=api)
    assert len(api.bodies) == 1
    # different pixels in one crop: a new request
    make_jpeg(world.crop(key, 0), (250, 250, 5), (96, 96))
    one_call(world, api=api)
    assert len(api.bodies) == 2
    # detail high is cached apart (the key does not see `detail` otherwise): own backend name, own entry, own call
    _, _, be_high, _ = one_call(world, api=api, detail="high")
    assert len(api.bodies) == 3 and be_high.name == "openai-responses-namer2-v1-detail-high" and api.bodies[-1]["input"][0]["content"][0]["detail"] == "high"
    assert len(list(world.cache.rglob("*.json"))) == 3


def test_no_instructions_no_include_even_with_a_system_text():
    be = API.NamerBackend(API.MODEL, api_key=FAKE_KEY)
    msgs = [{"role": "user", "content": [image_stub(), {"type": "text", "text": "hello"}]}]
    req = be.build_request("", [], msgs, {"type": "object"}, 2000)
    assert "instructions" not in req and "include" not in req and req["input"][0]["content"][0]["type"] == "image"
    assert be.wire(req)["input"][0]["content"][0] == {"type": "input_image", "image_url": "data:image/jpeg;base64,QUJD", "detail": "low"}
    assert req["input"][0]["content"][0]["type"] == "image"                                         # the built request itself is not mutated by wire()
    assert be.build_request("sys", [], msgs, None, 10)["instructions"] == "sys"
    with pytest.raises(ValueError):
        be.build_request("", [], [{"role": "assistant", "content": "x"}], None, 10)


def image_stub():
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "QUJD"}}


# ------------------------------------------------------------------------------------------------------------------ key hygiene
def test_key_comes_from_the_key_file_only(monkeypatch, tmp_path):
    f = tmp_path / "k.env"
    f.write_text("OPENAI_API_KEY=sk-from-file-123\n")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-from-environment-999")
    monkeypatch.setattr(NJ, "KEY_FILE", str(f))
    _, be = API.make_client(opener=FakeAPI(), cache_dir=tmp_path / "c")
    assert be.api_key == "sk-from-file-123"
    f.write_text("OTHER=1\n")
    with pytest.raises(SystemExit):
        API.make_client(opener=FakeAPI(), cache_dir=tmp_path / "c")
    for bad in (None, ""):
        with pytest.raises(SystemExit):
            API.NamerBackend(API.MODEL, api_key=bad)                                               # never falls back to the environment
    assert API.NJ.KEY_FILE == str(f) and API.MODEL == "gpt-6.1-terra" and API.EFFORT == "low"


def test_scrub_is_the_judges_and_hides_the_key():
    t = f"x {FAKE_KEY} y sk-abc-**** Bearer {FAKE_KEY} sk-proj-********************************ABCD"
    s = NJ.scrub(t, FAKE_KEY)
    assert FAKE_KEY not in s and "sk-" not in s and "ABCD" not in s and not any(w in s for w in key_windows())


def test_error_text_never_carries_the_key(world, capsys):
    msg = f"Incorrect API key provided: sk-proj-********************************ABCD. {FAKE_KEY} is wrong."

    def opener(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, io.BytesIO(json.dumps({"error": {"message": msg}}).encode()))
    rc = run(["run", "--arm", "N2", "--sets", "dev"], opener)                                      # 2 calls, both fail: recorded as errors (the breaker needs five)
    cap = capsys.readouterr()
    assert rc == 0 and Counter(r["status"] for r in world.out("N2", "dev").values()) == {"error": 2}
    assert "HTTP 401" in cap.out and "Incorrect API key provided" in cap.out and "ABCD" not in cap.out and "ApiError" not in cap.out
    assert_no_key(world, cap.out + cap.err)
    # the exception types the backend wraps: echoing the key in a connection error and in a plain exception
    for exc in (urllib.error.URLError(f"cannot reach host with {FAKE_KEY}"), RuntimeError(f"weird {FAKE_KEY}"), ValueError(f"bad json {FAKE_KEY}")):
        be = API.NamerBackend(API.MODEL, api_key=FAKE_KEY, opener=lambda req, timeout=0, e=exc: (_ for _ in ()).throw(e))
        with pytest.raises(API.ApiError) as ei:
            be.complete(be.build_request("", [], [{"role": "user", "content": "x"}], None, 10))
        assert FAKE_KEY not in str(ei.value) and not any(w in str(ei.value) for w in key_windows()) and ei.value.__cause__ is None


def test_transient_network_errors_are_retried_with_backoff_then_become_an_error(world):
    calls = []

    def opener(req, timeout=0):
        calls.append(1)
        raise urllib.error.URLError("connection refused")
    be = API.NamerBackend(API.MODEL, api_key=FAKE_KEY, opener=opener)
    with pytest.raises(API.ApiError, match="URLError"):
        be.complete(be.build_request("", [], [{"role": "user", "content": "x"}], None, 10))
    assert len(calls) == 4 and SLEEPS == [2, 4, 8]
    # one transient failure, then success
    state = {"n": 0}
    api = FakeAPI(world)

    def flaky(req, timeout=0):
        state["n"] += 1
        if state["n"] == 1:
            raise ConnectionResetError("reset")
        return api(req, timeout)
    SLEEPS.clear()
    _, _, _, out = one_call(world, api=flaky)
    assert out["rec"]["status"] == "ok" and SLEEPS == [2]


def test_http_5xx_after_the_backends_retries_is_an_error_row_not_a_crash(world):
    def hook(body, key):
        if key == ("val", "sA", "2"):
            raise http_error("https://x/v1/responses", 500, "server down")
    assert run(["run", "--arm", "N2"], FakeAPI(world, hook=hook)) == 0
    o = world.out("N2")
    assert o[("sA", "2")]["status"] == "error" and o[("sA", "2")]["pt"] == 0 and o[("sA", "2")]["usd"] is None and o[("sA", "2")]["choice"] is None
    assert Counter(r["status"] for r in o.values()) == {"ok": 4, "error": 1} and len(world.out("N2", "dev")) == 2
    assert SLEEPS.count(2) >= 1 and 32 in SLEEPS                                                    # the base class's five backoffs ran (patched sleep)


# ------------------------------------------------------------------------------------------------------------------ parsing: ok / none / bad / error
def test_statuses_ok_none_bad_error_and_the_record_format(world):
    def chooser(cands, key):
        return {("val", "sA", "1"): cands[2], ("val", "sA", "2"): "none of these"}.get(key, cands[0])

    def hook(body, key):
        if key == ("val", "sA", "3"):
            return "I think it is a kiwi"                                                           # not JSON -> bad
        if key == ("val", "sB", "1"):
            return json.dumps({"name": "pizza"})                                                    # JSON, not in the list -> bad
        if key == ("val", "sB", "2"):
            return json.dumps({"name": "FOOD SB 2 4"})                                              # normalised match of a candidate -> ok, the candidate as listed
    api = FakeAPI(world, chooser=chooser, hook=hook)
    assert run(["run", "--arm", "N2", "--sets", "val"], api) == 0
    o = world.out("N2")
    r1, r2, r3, rb1, rb2 = (o[k] for k in (("sA", "1"), ("sA", "2"), ("sA", "3"), ("sB", "1"), ("sB", "2")))
    assert (r1["status"], r1["choice"]) == ("ok", "food sA 1 2") and (r2["status"], r2["choice"]) == ("none", None)
    assert (r3["status"], r3["choice"]) == ("bad", None) and (rb1["status"], rb1["choice"]) == ("bad", None) and (rb2["status"], rb2["choice"]) == ("ok", "food sB 2 4")
    for r in (r1, r2, r3):
        assert set(r) == set(K.out_record(world.rows[("val", "sA", "1")], "N2", "ok")) and r["arm"] == "N2" and r["set"] == "val" and r["names"] is None
        assert r["list"] == world.rows[("val", r["scene"], r["inst"])]["list10"] and "none of these" not in r["list"]
        assert (r["pt"], r["ct"]) == (1000, 150) and r["usd"] == pytest.approx(1000 * 1.0e-6 + 150 * 5.0e-6)
    assert api.auth and set(api.auth) == {f"Bearer {FAKE_KEY}"}


def test_free_statuses_names_are_cleaned_in_order(world):
    names = {("val", "sA", "1"): ["  Beta   Food ", "beta foods", "Gamma"],                        # cleaned, the duplicate (same normalised string) dropped
             ("val", "sA", "2"): ["", "", ""], ("val", "sA", "3"): ["only one", "", ""]}
    api = FakeAPI(world, free=lambda key: names.get(key, ["x", "y", "z"]), hook=lambda body, key: "not json at all" if key == ("val", "sB", "1") else None)
    assert run(["run", "--arm", "N3", "--sets", "val"], api) == 0
    o = world.out("N3")
    assert (o[("sA", "1")]["status"], o[("sA", "1")]["names"]) == ("ok", ["beta food", "gamma"]) and o[("sA", "1")]["choice"] is None and o[("sA", "1")]["list"] is None
    assert (o[("sA", "2")]["status"], o[("sA", "2")]["names"]) == ("bad", []) and o[("sA", "3")]["names"] == ["only one"]
    assert (o[("sB", "1")]["status"], o[("sB", "1")]["names"]) == ("bad", []) and o[("sB", "2")]["status"] == "ok"
    assert o[("sB", "1")]["pt"] == 1000                                                             # a bad answer still reports its tokens and cost


def test_incomplete_or_empty_response_is_bad_with_its_cost(world):
    def opener(req, timeout=0):
        return FakeResp({"model": "gpt-6.1-terra", "status": "incomplete", "incomplete_details": {"reason": "max_output_tokens"}, "output": [{"type": "reasoning", "summary": []}],
                         "usage": {"input_tokens": 700, "output_tokens": 2000, "input_tokens_details": {"cached_tokens": 100}, "output_tokens_details": {"reasoning_tokens": 2000}}})
    _, _, _, out = one_call(world, api=opener)
    r = out["rec"]
    assert r["status"] == "bad" and (r["pt"], r["ct"]) == (700, 2000) and r["usd"] == pytest.approx(600e-6 + 100 * 0.05e-6 + 2000 * 5e-6)      # input_tokens includes the cached 100


# ------------------------------------------------------------------------------------------------------------------ cache, resume, plan order
def test_second_run_makes_zero_calls_even_without_the_output_files(world):
    api = FakeAPI(world)
    assert run(["run", "--arm", "N2"], api) == 0
    assert len(api.bodies) == N_INST and sum(len(world.out("N2", s)) for s in ("val", "dev")) == N_INST
    first = {s: world.out("N2", s) for s in ("val", "dev")}
    assert run(["run", "--arm", "N2"], api) == 0 and len(api.bodies) == N_INST                      # everything answered: nothing is even requested
    import shutil
    shutil.rmtree(world.root / "out")                                                               # out/ lost: the identical requests are served from the cache
    assert run(["run", "--arm", "N2"], api) == 0
    assert len(api.bodies) == N_INST and {s: world.out("N2", s) for s in ("val", "dev")} == first
    assert len(API.ledger_rows(world.cache)) == N_INST                                              # the ledger is only written by real calls


def test_resume_asks_only_the_missing_instances_and_drops_a_torn_line(world, capsys):
    api = FakeAPI(world)
    run(["run", "--arm", "N2"], api)
    p = API.p_out("N2", "val")
    lines = p.read_text().splitlines()
    assert len(lines) == 5
    p.write_text("\n".join(lines[:3]) + "\n" + lines[3][:25])                                        # killed in the middle of the fourth record: a torn last line
    import shutil
    shutil.rmtree(world.cache)                                                                      # a re-ask would now cost a real call: only the missing ones may be asked
    n0 = len(api.bodies)
    assert run(["run", "--arm", "N2"], api) == 0
    assert len(api.bodies) - n0 == 2 and "dropped a torn last line" in capsys.readouterr().out
    assert [json.loads(x)["inst"] for x in p.read_text().splitlines()[:3]] == [json.loads(x)["inst"] for x in lines[:3]]
    assert len(world.out("N2")) == 5 and len(p.read_text().splitlines()) == 5


def test_errors_are_skipped_on_resume_unless_retry_errors(world):
    def hook(body, key):
        if key == ("val", "sB", "1"):
            raise http_error("https://x", 500)
    api = FakeAPI(world, hook=hook)
    run(["run", "--arm", "N2", "--sets", "val"], api)
    assert world.out("N2")[("sB", "1")]["status"] == "error"
    n = len(api.bodies)
    run(["run", "--arm", "N2", "--sets", "val"], api)
    assert len(api.bodies) == n                                                                     # an error row is a result: skipped like any other
    good = FakeAPI(world)
    run(["run", "--arm", "N2", "--sets", "val", "--retry-errors"], good)
    assert len(good.bodies) == 1 and world.out("N2")[("sB", "1")]["status"] == "ok"                 # only the failed instance was asked; the last record wins
    assert len(API.p_out("N2", "val").read_text().splitlines()) == 6 and len(world.out("N2")) == 5


def test_plan_order_whole_plates_and_filters(world, monkeypatch, capsys):
    monkeypatch.setattr(API, "BATCH", 4)
    monkeypatch.setattr(API, "WORKERS", 1)                                                          # one worker thread: calls go out in plan order
    plan = world.plan + [dict(set="val", scene="sZ", inst="9", tier="val", plate_order=99)]
    K.write_jsonl(API.p_plan(), plan[:2] + [plan[-1]] + plan[2:-1] + [plan[0], plan[5]])             # a row without an instance row inside plate sA, and two duplicated rows at the end
    api = FakeAPI(world)
    assert run(["run", "--arm", "N2"], api) == 0
    seq = [world.key_of(b) for b in api.bodies]
    assert seq == [("val", "sA", "1"), ("val", "sA", "2"), ("val", "sA", "3"), ("val", "sB", "1"), ("val", "sB", "2"), ("dev", "sC", "1"), ("dev", "sC", "2")]
    out = capsys.readouterr().out
    assert "no instance row 1" in out and "to do 7" in out
    # batches are made of whole plates: sA (3) | sB + sC (2 + 2 = 4); plates never split across batches
    batches = [ln for ln in out.splitlines() if " batch " in ln]
    assert [re.search(r"(\d+) plate\(s\), (\d+) calls", b).groups() for b in batches] == [("1", "3"), ("2", "4")]
    assert [len(g) for g in API.group_plates([dict(row=dict(set="v", scene=sc)) for sc in "aabbbc"])] == [2, 3, 1]


def test_sets_filter_max_plates_and_max_usd_validation(world, capsys):
    api = FakeAPI(world)
    run(["run", "--arm", "N2", "--sets", "dev"], api)
    assert len(api.bodies) == 2 and len(world.out("N2", "dev")) == 2 and world.out("N2", "val") == {}
    run(["run", "--arm", "N2", "--max-plates", "1"], api)                                          # first plate of the plan only (val/sA); dev is done already
    assert len(api.bodies) == 5 and set(world.out("N2", "val")) == {("sA", "1"), ("sA", "2"), ("sA", "3")}
    run(["run", "--arm", "N2", "--max-plates", "2"], api)
    assert len(api.bodies) == 7 and len(world.out("N2", "val")) == 5
    assert "beyond --max-plates" in capsys.readouterr().out
    for bad in ("0", "-1", "15.5", "100"):
        with pytest.raises(SystemExit, match="max-usd"):
            run(["run", "--arm", "N3", "--max-usd", bad], api)
    assert run(["run", "--arm", "N3", "--max-usd", "14.0"], api) == 0                               # up to the track cap is allowed explicitly (the default ceiling is 13.0)
    assert len(world.out("N3", "val")) == 5


def test_second_runner_of_the_same_arm_refuses(world, capsys):
    api = FakeAPI(world)
    with API.run_lock("N2"):
        assert run(["run", "--arm", "N2"], api) == 3
        assert run(["run", "--arm", "N3"], api) == 0                                                # another arm is free
    assert "refused" in capsys.readouterr().out and len(api.bodies) == N_INST
    assert run(["run", "--arm", "N2"], api) == 0 and len(world.out("N2")) == 3 + 2 and len(world.out("N2", "dev")) == 2


def test_answers_are_appended_as_they_arrive_not_at_the_end_of_the_batch(world, monkeypatch):
    monkeypatch.setattr(API, "WORKERS", 1)
    monkeypatch.setattr(API, "BATCH", 100)                                                          # all seven calls are one batch
    state = {"n": 0}
    api = FakeAPI(world)

    def hook(body, key):
        if len(api.bodies) == 5:                                                                    # while the fifth call is in flight the earlier answers must already be on disk
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline and not state["n"]:
                state["n"] = sum(len(API.p_out("N2", s).read_text().splitlines()) for s in ("val", "dev") if API.p_out("N2", s).exists())
    api.hook = hook
    assert run(["run", "--arm", "N2"], api) == 0
    assert state["n"] >= 1 and len(api.bodies) == N_INST


def test_an_interrupted_run_keeps_its_records_releases_the_lock_and_resumes_without_duplicates(world):
    def hook(body, key):
        if key == ("val", "sB", "1"):
            raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        run(["run", "--arm", "N2"], FakeAPI(world, hook=hook))
    spend = json.loads((world.root / "spend.json").read_text())                                      # written in a finally
    assert spend["calls"] == len(API.ledger_rows(world.cache))
    assert run(["run", "--arm", "N2"], FakeAPI(world)) == 0                                          # the lock was released
    for sname, n in (("val", 5), ("dev", 2)):
        lines = [json.loads(x) for x in API.p_out("N2", sname).read_text().splitlines()]
        assert len(lines) == n and len({(r["scene"], r["inst"]) for r in lines}) == n and {r["status"] for r in lines} == {"ok"}      # every instance exactly once


def test_instances_without_candidates_are_skipped_and_counted(world, capsys):
    rows = [dict(r) for r in world.rows.values() if r["set"] == "dev"]
    rows[0]["list10"] = []
    K.write_jsonl(API.p_instances("dev"), rows)
    api = FakeAPI(world)
    run(["run", "--arm", "N2", "--sets", "dev"], api)
    assert len(api.bodies) == 1 and "no candidates 1" in capsys.readouterr().out and len(world.out("N2", "dev")) == 1
    run(["run", "--arm", "N3", "--sets", "dev"], api)                                                # the free arm needs no candidates
    assert len(world.out("N3", "dev")) == 2


def test_status_estimate_spend_and_an_empty_run_never_read_the_key(world, monkeypatch):
    run(["run", "--arm", "N2"], FakeAPI(world))
    monkeypatch.setattr(NJ, "load_key", lambda: (_ for _ in ()).throw(AssertionError("the key was read")))
    for cmd in (["status"], ["estimate", "--arm", "N2"], ["estimate", "--arm", "N4"], ["spend"], ["run", "--arm", "N2"]):                # the last one has nothing to do
        assert API.main(cmd) == 0


def test_cli_runs_in_isolated_mode_and_lists_its_commands():
    import subprocess
    exe = [sys.executable, "-I", str(Path(API.__file__))]
    r = subprocess.run(exe + ["--help"], capture_output=True, text=True, timeout=180)
    assert r.returncode == 0 and all(w in r.stdout for w in ("pilot", "run", "estimate", "spend", "status"))
    r = subprocess.run(exe + ["run", "--help"], capture_output=True, text=True, timeout=180)
    assert r.returncode == 0 and all(w in r.stdout for w in ("--arm", "{N2,N3,N4}", "--sets", "--max-usd", "--max-plates", "--retry-errors"))
    r = subprocess.run(exe + ["pilot", "--help"], capture_output=True, text=True, timeout=180)
    assert r.returncode == 0 and "--probe-high" in r.stdout
    r = subprocess.run(exe + ["run", "--arm", "N1"], capture_output=True, text=True, timeout=180)
    assert r.returncode == 2 and "invalid choice" in r.stderr                                      # only the three paid arms


def test_declared_settings_are_pinned():
    """docs/NAMER2.md 0.9 and the planner's brief: model, effort, detail, token cap, crop size and quality, threads, batch, caps, safety factor, default tokens, pilot size and seed."""
    assert (API.MODEL, API.EFFORT, API.DETAIL, API.MAX_OUTPUT_TOKENS) == ("gpt-6.1-terra", "low", "low", 2000)
    assert (API.CROP_PX, API.JPEG_QUALITY, API.WORKERS, API.BATCH) == (512, 90, 8, 40)
    assert (API.CAP_USD, API.RESERVE_USD, API.run_cap(), API.SAFETY, API.PROJECT_CAP_USD) == (15.0, 2.0, 13.0, 1.5, 75.0)
    assert API.DEFAULT_TOKENS == {"input": 1500, "output": 200} and (API.PILOT_N, API.PROBE_N, K.SEED_PILOT) == (40, 3, 20261204)
    assert API.ARMS == ("N2", "N3", "N4") and all(K.ARMS[a][2] == "api" for a in API.ARMS) and API.TRACK == "MAIN/namer2"
    assert API.NamerBackend.NAME == "openai-responses-namer2-v1" and API.NamerBackend.NAME != NJ.JudgeBackend.name != L.OpenAIResponsesBackend.name


def test_batches_of_forty_calls_over_eight_threads(tmp_path, monkeypatch, capsys):
    root = tmp_path / "nm2"
    w = World(root, {"val": {f"q{i:02d}": 1 for i in range(45)}}, size=32)
    monkeypatch.setattr(API, "NM2", root)
    pools, real = [], API.ThreadPoolExecutor
    monkeypatch.setattr(API, "ThreadPoolExecutor", lambda max_workers: (pools.append(max_workers), real(max_workers=max_workers))[1])
    assert run(["run", "--arm", "N2"], FakeAPI(w)) == 0
    batches = re.findall(r"batch (\d+): (\d+) plate\(s\), (\d+) calls", capsys.readouterr().out)
    assert batches == [("1", "40", "40"), ("2", "5", "5")] and pools == [8, 8]


# ------------------------------------------------------------------------------------------------------------------ budget
def test_budget_refusal_sends_nothing(world, capsys):
    api = FakeAPI(world)
    assert run(["run", "--arm", "N2", "--max-usd", "0.0001"], api) == 0
    out = capsys.readouterr().out
    assert api.bodies == [] and "STOPPED: budget" in out and "would pass the cap of 0.00 USD" in out and sum(len(world.out("N2", s)) for s in ("val", "dev")) == 0
    # the ledger already at the run cap: the default ceiling (15 - 2 = 13) refuses, with no --max-usd given
    world.cache.mkdir(parents=True, exist_ok=True)
    (world.cache / "ledger.jsonl").write_text(json.dumps(dict(model="gpt-6.1-terra", usd=12.999, tag="nm2:N3:val:x:1", input_tokens=1, output_tokens=1)) + "\n")
    assert run(["run", "--arm", "N2"], api) == 0 and api.bodies == [] and "STOPPED: budget" in capsys.readouterr().out
    assert API.spend_now(world.cache) == pytest.approx(12.999)


def test_max_usd_is_a_ceiling_on_the_ledger_total_not_on_this_run(world):
    world.cache.mkdir(parents=True, exist_ok=True)
    (world.cache / "ledger.jsonl").write_text(json.dumps(dict(model="gpt-6.1-terra", usd=5.0, tag="nm2:N3:val:x:1", input_tokens=1, output_tokens=1)) + "\n")
    api = FakeAPI(world)
    run(["run", "--arm", "N2", "--max-usd", "5.0005"], api)
    assert api.bodies == []                                                                         # 5.0 already spent: the first plate (3 x 0.00375) does not fit under 5.0005
    run(["run", "--arm", "N2", "--max-usd", "5.2"], api)
    assert len(api.bodies) == N_INST


def test_batch_estimate_uses_the_default_then_the_measured_tokens_with_the_safety_factor(world):
    assert API.cost_model("N2", world.cache)["measured"] is False
    assert API.batch_estimate("N2", 40, world.cache) == pytest.approx(40 * (1500 * 1.0 + 200 * 5.0) / 1e6 * 1.5)       # 0.15 USD
    run(["run", "--arm", "N2", "--sets", "dev"], FakeAPI(world, usage=(2000, 300)))
    cm = API.cost_model("N2", world.cache)
    assert cm["measured"] and cm["n"] == 2 and (cm["input"], cm["output"]) == (2000, 300)
    assert API.batch_estimate("N2", 40, world.cache) == pytest.approx(40 * (2000 + 300 * 5.0) / 1e6 * 1.5)
    assert API.cost_model("N3", world.cache)["measured"] is False                                    # per arm: N3 has no measurement yet


def test_batches_are_trimmed_by_whole_plates_to_fit_under_the_cap(world, capsys):
    # default cost 1500 in + 200 out = 0.0025 per call, x1.5 = 0.00375: the three plates (7 calls, 0.02625) do not fit under 0.012; plate sA alone (0.01125) does;
    # after it the measured cost (1000 in + 150 out = 0.00175) lets plate sB fit too (0.00525 + 0.00525 = 0.0105); plate sC would reach 0.014 > 0.012: whole plates only
    api = FakeAPI(world)
    assert run(["run", "--arm", "N2", "--max-usd", "0.012"], api) == 0
    assert set(world.out("N2", "val")) == {(s, i) for s, i in [("sA", "1"), ("sA", "2"), ("sA", "3"), ("sB", "1"), ("sB", "2")]} and world.out("N2", "dev") == {}
    out = capsys.readouterr().out
    assert "STOPPED: budget" in out and "dev/sC" in out
    assert API.spend_now(world.cache) <= 0.012


def test_the_clients_hard_cap_stops_the_run_without_error_rows(world):
    client, _ = API.make_client(opener=FakeAPI(world), key=FAKE_KEY, cache_dir=world.cache, max_usd=0.0001)
    got = []
    st = API.execute("N2", [dict(row=r, free_names=None) for r in world.rows.values()], client, got.append, cap_usd=99.0, cache_dir=world.cache, log=lambda *_: None)
    assert got == [] and st["stopped"].startswith("hard cap of the client") and st["n"] == 0 and API.spend_now(world.cache) == 0.0


def test_a_batch_where_every_call_fails_stops_the_run_and_records_nothing(world, capsys):
    def hook(body, key):
        raise http_error("https://x", 401, "bad key")
    api = FakeAPI(world, hook=hook)
    assert run(["run", "--arm", "N2"], api) == 4
    out = capsys.readouterr().out
    assert "STOPPED: api failure: all 7 calls of a batch failed" in out and "HTTP 401" in out
    assert all(world.out("N2", s) == {} for s in ("val", "dev"))                                    # nothing recorded: after the cause is fixed the run simply goes on
    assert len(api.bodies) == N_INST
    good = FakeAPI(world)
    assert run(["run", "--arm", "N2"], good) == 0 and len(good.bodies) == N_INST


# ------------------------------------------------------------------------------------------------------------------ N4
def test_n4_uses_the_union_list_and_skips_instances_without_n3_names(world, capsys):
    free = {("val", "sA", "1"): ["food sa 1 0", "beta food", "gamma food"]}                         # the first is list10[0] again (normalised): not added twice
    run(["run", "--arm", "N3", "--max-plates", "1"], FakeAPI(world, free=lambda k: free.get(k, ["alpha food", "beta food", "gamma food"])))
    assert len(world.out("N3")) == 3
    r3 = API.load_out("N3", "val")[("sA", "1")]
    assert r3["names"] == ["food sa 1 0", "beta food", "gamma food"]
    api = FakeAPI(world, chooser=lambda cands, key: "beta food" if key == ("val", "sA", "1") else cands[-2])
    capsys.readouterr()
    assert run(["run", "--arm", "N4"], api) == 0
    out = capsys.readouterr().out
    assert len(api.bodies) == 3 and "skipped without N3 names 4 (n3_missing 4)" in out                     # sB (2) and sC (2) have no N3 record
    o = world.out("N4")
    l10 = world.rows[("val", "sA", "1")]["list10"]
    assert o[("sA", "1")]["list"] == l10 + ["beta food", "gamma food"] and o[("sA", "1")]["choice"] == "beta food" and o[("sA", "1")]["status"] == "ok"
    seen = [b["text"]["format"]["schema"]["properties"]["name"]["enum"] for b in api.bodies if world.key_of(b) == ("val", "sA", "1")]
    assert seen == [l10 + ["beta food", "gamma food", "none of these"]]
    assert o[("sA", "2")]["list"] == world.rows[("val", "sA", "2")]["list10"] + ["alpha food", "beta food", "gamma food"] and o[("sA", "2")]["choice"] == "gamma food"
    assert world.out("N4", "dev") == {} and len(o) == 3
    # N3 'bad' and 'error' records are not names either: still skipped and counted
    p = API.p_out("N3", "val")
    recs = [json.loads(x) for x in p.read_text().splitlines()]
    recs[0].update(status="bad", names=[])
    recs[1].update(status="error", names=None)
    K.write_jsonl(p, recs)
    K.write_jsonl(API.p_out("N4", "val"), [])
    capsys.readouterr()
    api4 = FakeAPI(world)
    run(["run", "--arm", "N4"], api4)
    assert "skipped without N3 names 6 (n3_bad 1, n3_error 1, n3_missing 4)" in capsys.readouterr().out
    assert api4.bodies == [] and len(world.out("N4")) == 1                                       # only the instance whose N3 answer has names is processed (its request is cached from the first N4 run)


def test_n4_with_nothing_added_is_the_n2_request_served_from_the_cache(world):
    run(["run", "--arm", "N2", "--sets", "dev"], FakeAPI(world))
    run(["run", "--arm", "N3", "--sets", "dev"], FakeAPI(world, free=lambda k: [f"food sc {k[2]} 0", f"FOOD SC {k[2]} 1", f"food sc {k[2]} 2"]))     # every N3 name is already in that instance's list10
    api = FakeAPI(world)
    run(["run", "--arm", "N4", "--sets", "dev"], api)
    assert api.bodies == []                                                                         # identical request: cache hit, no cost
    n2, n4 = world.out("N2", "dev"), world.out("N4", "dev")
    assert len(n4) == 2 and all(n4[k]["choice"] == n2[k]["choice"] and n4[k]["list"] == n2[k]["list"] and n4[k]["arm"] == "N4" for k in n4)
    assert API.cost_model("N4", world.cache)["measured"] is False                                    # nothing was spent for N4


# ------------------------------------------------------------------------------------------------------------------ estimate, spend, status
def test_estimate_default_then_measured(world, capsys):
    assert run(["estimate", "--arm", "N2"]) == 0
    out = capsys.readouterr().out
    assert "stated default 1500 in / 200 out tokens per call" in out and "0.00250 USD per call" in out and "remaining plan instances 7" in out
    assert "projected 0.0175 USD (0.0263 with the safety factor 1.5)" in out
    assert not (world.root / "spend.json").exists() and not world.cache.exists()                     # estimate neither sends nor writes
    run(["run", "--arm", "N2", "--sets", "val"], FakeAPI(world))
    capsys.readouterr()
    run(["estimate", "--arm", "N2"])
    out = capsys.readouterr().out
    assert "measured over 5 real calls" in out and "mean 1000 in / 150 out" in out and "0.00175 USD per call" in out and "remaining plan instances 2" in out
    run(["estimate", "--arm", "N3"])
    out = capsys.readouterr().out
    assert "no measurement of N3" in out and "N2's measured tokens" in out and "remaining plan instances 7" in out
    run(["estimate", "--arm", "N4"])
    out = capsys.readouterr().out
    assert "waiting for N3 names 7" in out and "remaining plan instances 7" in out


def test_spend_json_like_the_judges_with_this_tracks_numbers(world, capsys):
    run(["run", "--arm", "N2"], FakeAPI(world))
    run(["run", "--arm", "N3", "--sets", "dev"], FakeAPI(world))
    capsys.readouterr()
    assert run(["spend"]) == 0
    s = json.loads((world.root / "spend.json").read_text())
    total = API.spend_now(world.cache)
    assert s["track"] == "MAIN/namer2" and s["cap_usd"] == 15.0 and s["project_cap_usd"] == 75.0 and s["calls"] == 9
    assert s["total_usd"] == pytest.approx(total) and total == pytest.approx(9 * (1000e-6 + 150 * 5e-6))
    assert s["project_before_usd"] == 5.412042 and s["project_total_usd"] == pytest.approx(5.412042 + total, abs=1e-6)
    assert set(s["by_run"]) == {"N2", "N3"} and s["by_run"]["N2"]["calls"] == 7 and s["by_run"]["N3"]["calls"] == 2 and s["by_run"]["N2"]["input_tokens"] == 7000
    assert s["by_model"]["gpt-6.1-terra"]["calls"] == 9
    assert "N2" in capsys.readouterr().out
    assert_no_key(world)


def test_project_before_is_read_from_the_namejudge_record():
    assert API.PROJECT_SPEND == API.REPO / "results" / "namejudge" / "spend.json"
    if API.PROJECT_SPEND.exists():
        assert isinstance(API.project_before(), float)


def test_spend_json_when_the_project_record_is_missing(world, monkeypatch):
    monkeypatch.setattr(API, "PROJECT_SPEND", world.root / "nope.json")
    s = API.write_spend(world.cache)
    assert s["project_before_usd"] is None and s["project_total_usd"] is None and s["total_usd"] == 0.0


def test_status_counts_per_arm_and_set(world, capsys):
    run(["run", "--arm", "N2"], FakeAPI(world, chooser=lambda c, k: "none of these" if k == ("val", "sA", "1") else c[0],
                                         hook=lambda b, k: (_ for _ in ()).throw(http_error("https://x", 500)) if k == ("dev", "sC", "2") else None))
    run(["run", "--arm", "N3", "--max-plates", "1"], FakeAPI(world))
    capsys.readouterr()
    assert run(["status"]) == 0
    rows = {tuple(ln.split()[:2]): ln.split() for ln in capsys.readouterr().out.splitlines() if ln.split()[:1] in (["N2"], ["N3"], ["N4"])}
    assert rows[("N2", "val")][2:9] == ["5", "5", "4", "1", "0", "0", "0"] and rows[("N2", "dev")][2:9] == ["2", "2", "1", "0", "0", "1", "0"]
    assert rows[("N3", "val")][2:9] == ["5", "3", "3", "0", "0", "0", "2"] and rows[("N3", "dev")][2:9] == ["2", "0", "0", "0", "0", "0", "2"]
    assert rows[("N4", "val")][2:9] == ["5", "0", "0", "0", "0", "0", "5"]


# ------------------------------------------------------------------------------------------------------------------ the pilot
@pytest.fixture()
def pilot_world(tmp_path, monkeypatch):
    spec = {"val": {f"p{i:02d}": 3 for i in range(14)}, "dev": {"d01": 2}}
    root = tmp_path / "nm2"
    w = World(root, spec, size=48)
    monkeypatch.setattr(API, "NM2", root)
    pj = tmp_path / "ps.json"
    pj.write_text(json.dumps({"project_total_usd": 5.412042}))
    monkeypatch.setattr(API, "PROJECT_SPEND", pj)
    hold = tmp_path / "hold.txt"
    hold.write_text("Sushi\n")
    monkeypatch.setattr(D, "HOLD_FILE", hold)
    # a kcal_inputs-like table: two scored rows on some instances (gid), a non-scored row, a row of another arm, a row without a link
    rows = []
    for (sname, scene, inst) in w.rows:
        if sname != "val":
            continue
        for g in range(2 if int(inst) == 1 else 1):
            rows.append(dict(arm="FROZEN1", role="scored", scene=scene, gid=str(10 * int(inst) + g), a5_inst=inst, family="Apple"))
    rows += [dict(arm="FROZEN1", role="extra", scene="p00", gid="99", a5_inst="1", family="Apple"), dict(arm="BASE", role="scored", scene="p00", gid="98", a5_inst="1", family="Apple"),
             dict(arm="FROZEN1", role="scored", scene="p00", gid="97", a5_inst="", family="Apple")]
    csvp = tmp_path / "kcal_inputs.csv"
    with open(csvp, "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["arm", "role", "scene", "gid", "a5_inst", "family"])
        wr.writeheader()
        wr.writerows(rows)
    w.tables = {"val": csvp}
    w.n_rows = sum(1 for r in rows if r["arm"] == "FROZEN1" and r["role"] == "scored" and r["a5_inst"])
    return w


def test_pilot_draw_is_the_declared_one(pilot_world):
    n_rows, keys = API.pilot_instances(pilot_world.tables)
    rows = D.fit_rows(pilot_world.tables)["val"]
    assert len(rows) == pilot_world.n_rows == 14 * 3 + 14 and n_rows == 40
    expect = random.Random(20261204).sample(sorted(rows, key=lambda r: (r["scene"], r["gid"])), 40)
    assert keys == list(dict.fromkeys((r["scene"], str(r["a5_inst"])) for r in expect)) and 1 < len(keys) <= 40
    assert API.pilot_instances(pilot_world.tables) == (n_rows, keys)                                  # reproducible
    assert all(("val", s, i) in pilot_world.rows for s, i in keys)


def test_pilot_runs_n2_and_n3_reports_tokens_and_cost_and_leaves_out_untouched(pilot_world, capsys):
    w = pilot_world
    api = FakeAPI(w, hook=lambda b, k: "garbage" if k == ("val", "p00", "1") else None)
    out = []
    a = API.build_parser().parse_args(["pilot"])
    assert API.cmd_pilot(a, opener=api, key=FAKE_KEY, log=out.append, tables=w.tables) == 0
    text = "\n".join(out)
    _, keys = API.pilot_instances(w.tables)
    n = len(keys)
    assert len(api.bodies) == 2 * n and sum("Candidates" in b["input"][0]["content"][-1]["text"] for b in api.bodies) == n
    assert f"{n} answers ({n} sent, 0 from the cache)" in text and "mean tokens 1000 in / 150 out per call" in text and "per instance, N2 + N3 together" in text
    assert "parse rate 1.000" in text or "parse rate 0.9" in text
    rep = json.loads((w.root / "pilot" / "pilot_report.json").read_text())
    assert rep["summary"]["N2"]["n"] == n and rep["summary"]["N2"]["usd_per_item"] == pytest.approx(1000e-6 + 150 * 5e-6) and rep["probe"] is None
    assert {tuple(x) for x in rep["instances"]} == set(keys)
    assert len((w.root / "pilot" / "N2.jsonl").read_text().splitlines()) == n and not (w.root / "out").exists()      # the pilot does not write out/
    assert "true_name" not in json.dumps(rep) and "Apple" not in json.dumps(rep)                      # nothing from the ground-truth side of the draw is kept
    s = json.loads((w.root / "spend.json").read_text())
    assert s["by_run"]["N2"]["calls"] == n and s["by_run"]["N3"]["calls"] == n
    assert any("projection" in ln for ln in out)
    # the full run re-asks the identical requests: the pilot instances cost nothing, the others are real calls
    before = len(api.bodies)
    assert run(["run", "--arm", "N2", "--sets", "val"], api) == 0
    assert len(api.bodies) - before == 14 * 3 - n and len(w.out("N2")) == 14 * 3
    before = len(api.bodies)
    run(["run", "--arm", "N3", "--sets", "val"], api)
    assert len(api.bodies) - before == 14 * 3 - n
    assert_no_key(w, capsys.readouterr().out)


def test_pilot_probe_high_resends_three_instances_apart_and_prints_the_ratio(pilot_world):
    w = pilot_world
    api = FakeAPI(w)
    out = []
    a = API.build_parser().parse_args(["pilot", "--probe-high"])
    assert a.probe_high is True
    API.cmd_pilot(a, opener=api, key=FAKE_KEY, log=out.append, tables=w.tables)
    _, keys = API.pilot_instances(w.tables)
    high = [b for b in api.bodies if b["input"][0]["content"][0]["detail"] == "high"]
    assert len(high) == 6 and len(api.bodies) == 2 * len(keys) + 6                                  # three instances x the two call kinds
    assert {w.key_of(b)[1:] for b in high} == set(keys[:3])
    rep = json.loads((w.root / "pilot" / "pilot_report.json").read_text())
    assert rep["probe"]["N2"]["n"] == 3 and rep["probe"]["ratio_all"] == pytest.approx(3.0) and rep["probe"]["N2"]["pt_low"] == 3000 and rep["probe"]["N2"]["pt_high"] == 9000
    assert any("probe detail high / low" in ln and "ratio 3.0" in ln for ln in out)
    pr = [json.loads(x) for x in (w.root / "pilot" / "probe_high.jsonl").read_text().splitlines()]
    assert len(pr) == 6 and {r["arm"] for r in pr} == {"N2-high", "N3-high"} and not (w.root / "out").exists()      # a separate file; never in out/
    s = json.loads((w.root / "spend.json").read_text())
    assert s["by_run"]["probe"]["calls"] == 6 and s["by_run"]["N2"]["calls"] == len(keys)             # the probe is its own run in the ledger: it does not move N2's measured mean
    assert API.cost_model("N2", w.cache)["input"] == 1000 and API.cost_model("N2", w.cache)["n"] == len(keys)
    # run it again: everything is cached, nothing is sent
    n = len(api.bodies)
    API.cmd_pilot(a, opener=api, key=FAKE_KEY, log=lambda *_: None, tables=w.tables)
    assert len(api.bodies) == n


def test_pilot_against_a_failing_api_reports_it_and_exits_nonzero(pilot_world):
    api = FakeAPI(pilot_world, hook=lambda b, k: (_ for _ in ()).throw(http_error("https://x", 400, "bad request")))
    out = []
    rc = API.cmd_pilot(API.build_parser().parse_args(["pilot", "--probe-high"]), opener=api, key=FAKE_KEY, log=out.append, tables=pilot_world.tables)
    text = "\n".join(out)
    assert rc == 4 and "STOPPED: api failure" in text and "HTTP 400" in text and "pilot done" in text                        # reported, and the report is still written
    rep = json.loads((pilot_world.root / "pilot" / "pilot_report.json").read_text())
    assert rep["summary"]["N2"]["n"] == 0 and rep["probe"]["ratio_all"] is None and len(rep["stopped"]) >= 2
    assert API.spend_now(pilot_world.cache) == 0.0


def test_pilot_without_an_instance_table_sends_nothing(pilot_world):
    (pilot_world.root / "data" / "val" / "instances.jsonl").unlink()
    api = FakeAPI(pilot_world)
    out = []
    assert API.cmd_pilot(API.build_parser().parse_args(["pilot"]), opener=api, key=FAKE_KEY, log=out.append, tables=pilot_world.tables) == 2
    assert api.bodies == [] and any("nothing to send" in x for x in out)


# ------------------------------------------------------------------------------------------------------------------ the key never reaches a file or the screen
def test_a_full_session_leaves_no_key_window_anywhere(pilot_world, capsys):
    w = pilot_world
    api = FakeAPI(w, hook=lambda b, k: (_ for _ in ()).throw(http_error("https://x", 500, f"echo {FAKE_KEY}")) if k == ("val", "p01", "2") else None)
    API.cmd_pilot(API.build_parser().parse_args(["pilot", "--probe-high"]), opener=api, key=FAKE_KEY, tables=w.tables)
    for arm in ("N3", "N2", "N4"):
        run(["run", "--arm", arm], api)
    run(["spend"])
    run(["status"])
    run(["estimate", "--arm", "N4"])
    cap = capsys.readouterr()
    assert FAKE_KEY not in cap.out + cap.err and not any(x in cap.out + cap.err for x in key_windows())
    assert api.auth and set(api.auth) == {f"Bearer {FAKE_KEY}"}
    errs = [json.loads(x) for arm in ("N2", "N3", "N4") for x in API.p_out(arm, "val").read_text().splitlines() if json.loads(x)["status"] == "error"]
    assert errs and {(e["scene"], e["inst"]) for e in errs} == {("p01", "2")}                           # the failure whose text echoed the key really happened, and was recorded as an error
    files = out_files(w)
    assert len(files) > 20
    assert_no_key(w, cap.out)
    for f in w.cache.rglob("*.json"):                                                               # and no image bytes in any saved request
        t = f.read_text()
        assert "data:image" not in t and not re.search(r"[A-Za-z0-9+/=]{100,}", t)


# ------------------------------------------------------------------------------------------------------------------ the real tables (read only, skipped when absent)
@pytest.mark.skipif(not (K.NM2 / "data" / "val" / "instances.jsonl").exists(), reason="the namer2 data are not on this machine")
def test_real_val_pilot_draw_resolves_and_real_crops_prepare():
    n_rows, keys = API.pilot_instances()
    assert n_rows == 40 and 1 < len(keys) <= 40
    table = API.load_instances("val")
    assert [k for k in keys if k not in table] == []
    row = table[keys[0]]
    call = API.build_call(row, "N2")
    imgs = [b for b in call["messages"][0]["content"] if b["type"] == "image"]
    assert len(imgs) == len(row["crops"]) and all(Image.open(io.BytesIO(base64.b64decode(b["source"]["data"]))).size == (512, 512) for b in imgs)
    assert call["cands"] == row["list10"] and len(call["schema"]["properties"]["name"]["enum"]) == len(row["list10"]) + 1


# ------------------------------------------------------------------------------------------------------------------ opt-in: the REAL key against the real files (not run by default)
@pytest.mark.skipif(not os.environ.get("NAMER2_REAL_KEY_SCAN"), reason="opt-in (docs/NAMER2.md 0.9): reads the real key file into memory and scans the files of this track; run it after the real pilot with NAMER2_REAL_KEY_SCAN=1")
def test_the_real_key_is_in_no_file_written_by_the_tool(monkeypatch):
    """No 12-character window of the real key (nor the key) in the request cache, the ledger, the outputs, spend.json, the pilot files, the code, this test and the document.  The key is held in memory
    only; the assertion message carries file names, never text."""
    monkeypatch.setattr(NJ, "KEY_FILE", REAL_KEY_FILE)
    try:
        key = NJ.load_key()
    except SystemExit:
        pytest.skip("no key file on this machine")
    wins = [key[i:i + 12] for i in range(len(key) - 11)]
    base = K.NM2
    files = [p for d in ("llm_cache", "out", "pilot") if (base / d).exists() for p in (base / d).rglob("*") if p.is_file()]
    files += [p for p in (base / "spend.json",) if p.exists()]
    files += [Path(API.__file__), Path(__file__), API.REPO / "docs" / "NAMER2.md"]
    bad = [p.name for p in files if p.exists() and (key in (t := p.read_text(errors="ignore")) or any(w in t for w in wins))]
    assert not bad, f"key text found in {len(bad)} file(s): {bad[:3]}"
    assert len(files) >= 3


# ---------------------------------------------------------------- amendment A2: a double quote inside an enum entry
def test_safe_enum_replaces_the_double_quote_and_the_answer_maps_back():
    row = {"set": "sealed", "scene": "s1", "inst": "1", "crops": ["a.jpg"], "list10": ['chicken "wings"', "fritter", "kiwi"], "list30": [], "a5_name": "kiwi"}
    kind, cands = API.arm_task("N2", row)
    _, schema = API.K.instance_task(row, kind, cands)
    sent = API.safe_enum(schema)
    enum = sent["properties"]["name"]["enum"]
    assert enum == ["chicken 'wings'", "fritter", "kiwi", API.K.NONE]                       # no double quote reaches the API
    assert schema["properties"]["name"]["enum"][0] == 'chicken "wings"'                    # the original schema is not changed in place
    assert API.K.parse_choice(json.dumps({"name": "chicken 'wings'"}), cands) == ("ok", 'chicken "wings"')      # mapped back to the original candidate
    plain = {"properties": {"name": {"type": "string", "enum": ["a", "b"]}}}
    assert API.safe_enum(plain) is plain                                                    # nothing to change: the same object, the same cache key as before
    assert API.safe_enum({"type": "object"}) == {"type": "object"}                           # a free-naming schema has no enum
