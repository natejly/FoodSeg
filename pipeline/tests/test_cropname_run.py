import json
from pathlib import Path

from PIL import Image

from eval import cropname_arms as A
from eval import cropname_run as R


def _bundle(tmp_path: Path) -> Path:
    b = tmp_path / "b"
    sd = b / "crops" / "sam" / "s1"
    sd.mkdir(parents=True)
    meta = {"scene": "s1", "instances": {"1": {"views": [{}, {}]}, "2": {"views": [{}]}}, "overview_frames": [0, 3]}
    (sd / "meta.json").write_text(json.dumps(meta))
    for f in [f"{k}_{r}_{v}.jpg" for k, n in (("1", 2), ("2", 1)) for r in range(n) for v in A.VARIANTS] + [f"overview_{r}{m}.jpg" for r in range(2) for m in ("", "_marked")]:
        Image.new("RGB", (16, 16), (len(f) * 7 % 255, 10, 10)).save(sd / f)
    (b / "scenes_dev.txt").write_text("s1\n")
    (b / "vocab.json").write_text(json.dumps({"table": ["gyoza", "falafel", "chicken nuggets", "tofu"], "oracle": ["gyoza", "falafel"]}))
    return b


class Fake(R.Caller):
    def __init__(self, log):
        self.log, self.cache, self.usage, self.workers = log, {}, {}, 4
        import threading
        self.lock = threading.Lock()
        self.model, self.think = "fake", False

    def one(self, tag, images, text, schema):
        if "numbered" in text:
            ans = {"items": [{"id": 1, "name": "gyoza"}, {"id": 2, "name": "falafel"}]}
        elif "List every" in text or "list every" in text.lower():
            ans = {"items": [{"name": "gyoza", "ingredients": [], "container": "plate"}, {"name": "falafel", "ingredients": [], "container": "plate"}]}
        else:
            enum = schema["properties"]["name"].get("enum")
            ans = {"name": enum[0] if enum else ("falafel" if len(images) == 1 else "gyoza")}
        return {"key": "k", "tag": tag, "text": json.dumps(ans), "pt": 10, "ct": 2, "s": 0.0}


def test_run_source_all_arms(tmp_path):
    b = _bundle(tmp_path)
    C = Fake(tmp_path / "calls.jsonl")
    vocab = json.loads((b / "vocab.json").read_text())
    names, cands = R.run_source(C, b, "dev", "sam", ["s1"], ("plain", "dim"), vocab, None, None, {"O", "C", "P"})
    assert names["O-plain-j"]["s1"] == {"1": "gyoza", "2": "falafel"}
    assert names["S"]["s1"]["list"] == ["gyoza", "falafel"]
    assert names["C-dim-b"]["s1"]["1"] == "gyoza"
    assert set(cands["C-dim-c"]["s1"]["1"]) >= {"gyoza", "falafel"}
    assert names["P-O-dim-sc"]["s1"] == {"1": "gyoza", "2": "falafel"}
    assert "C-plain-o" in names and "P-C-dim-c" in names


def test_snap():
    assert R.snap("Chicken Nugget", ["chicken nuggets"]) == "chicken nuggets"
    assert R.snap("x", ["y"]) is None
