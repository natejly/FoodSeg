import json

from eval import name3d_arms as N
from eval import name3d_run as R

GEOM = {"height_cm": 4.2, "long_cm": 8.4, "short_cm": 6.0, "prism_ml": 140.0, "shape": "round"}


class Fake:
    """Stands in for the vLLM caller: open prompts answer 'apple pie', closed prompts pick the LAST candidate."""
    usage: dict = {}

    def __init__(self):
        self.prompts = []

    def batch(self, tag, tasks):
        out = []
        for imgs, text, schema in tasks:
            self.prompts.append((len(imgs), text))
            enum = schema["properties"]["name"].get("enum") if "name" in schema["properties"] else None
            if "items" in schema["properties"]:
                ids = schema["properties"]["items"]["items"]["properties"]["id"]["enum"]
                out.append({"text": json.dumps({"items": [{"id": i, "name": "banana"} for i in ids]}), "pt": 1, "ct": 1})
            else:
                out.append({"text": json.dumps({"name": enum[-1] if enum else "apple pie"}), "pt": 1, "ct": 1})
        return out


def _inst():
    c4 = ([f"c{i}.jpg" for i in range(4)], [1.0, 2.0, 3.0, 4.0])
    n5 = ([f"n{i}.jpg" for i in range(5)], [5.0, 4.0, 3.0, 2.0, 1.0])
    return {("s1", "1"): {"c4": c4, "n5": n5, "geom": GEOM}, ("s1", "2"): {"c4": c4, "n5": None, "geom": None}}


VOCAB = {"table": ["apple", "apple pie", "apple sauce", "banana", "kiwi"]}


def test_recipes_label_set_and_text_only_when_requested():
    F = Fake()
    names, cands, L30 = R.run_recipes(F, _inst(), VOCAB, None, None, ["c4", "n1", "n3", "n5"], ["T0", "T1"], "gt")
    for lab in ("c4.T0.Cj", "c4.T1.Cj", "n1.T0.Cj", "n3.T0.Cmaj", "n3.T0.Carea", "n5.T1.Carea", "n5.T0.Osc"):
        assert lab in names, lab
    assert "n5.T0.Cj" in names and "s1" in names["n5.T0.Cj"] and "1" in names["n5.T0.Cj"]["s1"]
    assert "2" not in names["n5.T0.Cj"]["s1"]                         # no 3D views -> no n-arm answer (counted wrong by the scorer)
    assert "2" in names["c4.T0.Cj"]["s1"]                             # the study's views exist
    assert names["c4.T0.Cj"]["s1"]["1"] == L30[("T0", "c4", ("s1", "1"))][-1]    # closed choice = last candidate of the list
    t1 = [t for n, t in F.prompts if "3D reconstruction" in t]
    assert t1 and all("4.2 cm tall" in t and "8.4 cm long" in t for t in t1) and not any("3D reconstruction" in t for n, t in F.prompts[:3])


def test_wvote_interleave_size_text():
    assert N.wvote(["a", "b", "b"], [5.0, 1.0, 1.0]) == "a"
    assert N.wvote(["a", "b", "b"], [1.0, 1.0, 1.0]) == "b"
    assert N.wvote([None, None], [1.0, 1.0]) is None
    assert N.wvote(["Apples", "apple"], [1.0, 1.0]) == "Apples"
    assert N.interleave(["a", "b", "c"], ["b", "d"], 4) == ["a", "b", "d", "c"]
    t = N.size_text(GEOM)
    assert "about 4.2 cm tall, 8.4 cm long and 6.0 cm wide" in t and "volume of about 75 mL" in t and "round" in t
    assert N.size_text(None) == ""
    assert N.size_phrase(GEOM) == "a large, round piece of food"


def test_c2_sources_and_f3():
    F = Fake()
    inst = _inst()
    retr = {"gt": {"s1": {"1": {"n5": {"V1": [f"r{i}" for i in range(30)]}, "n5q0.5": {"V1": [f"q{i}" for i in range(30)]}}}}}
    L30 = {("T0", "c4", ("s1", "1")): [f"f{i}" for i in range(30)]}
    truth = {"gt": {"s1": {"1": "gyoza"}}}
    names, cands = R.run_c2(F, inst, retr, "gt", L30, "n5q0.5", truth)
    assert set(names) >= {"C2.R.k5.K10.T0", "C2.Q.k5.K30.T1", "C2.U.k5.K10.T0", "F3.c4.T0", "F3.n5.T1"}
    assert names["C2.R.k5.K10.T0"]["s1"]["1"] == "r9"                  # last of the top-10
    assert names["C2.U.k5.K10.T0"]["s1"]["1"] == "r4"                  # f0 r0 f1 r1 ... f4 r4
    lst = cands["F3.n5.T0.list"]["s1"]["1"]
    assert len(lst) == 30 and "gyoza" in lst and lst.count("gyoza") == 1


def test_scene_arms_prompt_and_schema():
    F = Fake()
    assert "item 1: 4.2 cm tall" in N.size_line("1", GEOM) and N.size_line("2", None) == "item 2: no measurement"
    p = N.scene_size_prompt(2, [N.size_line("1", GEOM)])
    assert "measured these real-world sizes: item 1" in p and "{" in p
    assert "real-world sizes" not in N.scene_size_prompt(2, None)
