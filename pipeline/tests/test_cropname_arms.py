import json

from eval import cropname_arms as A


def test_vote_majority_and_tie_goes_to_joint():
    assert A.vote("gyoza", ["gyoza", "dumpling", None, "gyozas"]) == "gyoza"
    assert A.vote(None, []) is None
    assert A.vote(None, ["a", "b"]) == "a"


def test_vote_tie_joint():
    assert A.vote("falafel", ["tofu", "falafel", "tofu", "falafel"]) == "falafel"
    assert A.vote("falafel", ["tofu", "tofu"]) == "tofu"


def test_parse_json_takes_last_object_after_think():
    assert A.parse_json('<think>maybe {"name": "x"}</think> {"name": "kiwi"}') == {"name": "kiwi"}
    assert A.parse_json("no json here") is None
    assert A.parse_json('```json\n{"items": [{"id": 1, "name": "a"}]}\n```')["items"][0]["id"] == 1


def test_lexical_shortlist_prefers_overlap():
    vocab = ["chicken nuggets", "chicken breast", "tofu", "fried tofu", "muffin"]
    sl = A.shortlist([("chicken nugget", 1.0)], vocab, 2)
    assert sl[0] == "chicken nuggets" and len(sl) == 2


def test_schemas():
    assert A.closed_schema(["a", "b"])["properties"]["name"]["enum"] == ["a", "b"]
    s = A.plate_schema([1, 2], ["x"])
    assert s["properties"]["items"]["items"]["properties"]["id"]["enum"] == [1, 2]
    json.dumps(s)


def test_dedupe_drops_generic_and_plural_dupes():
    assert A.dedupe(["Gyoza", "gyozas", "food", " muffin "]) == ["gyoza", "muffin"]
