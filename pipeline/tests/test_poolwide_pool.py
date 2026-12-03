from eval import poolwide_pool as P


def row(i, cat, **kw):
    return {"id": i, "category": cat, "name": cat.lower(), "volume_ml": 100.0, "volume_source": "mesh_weld", "extent_m": [0.05] * 3, **kw}


def test_statuses():
    base = [row("a", "Apple"), row("b", "Bagel")]
    extra = [row("c", "Cake"), row("d", "Donut"), row("e", "Egg"), row("f", "Fig")]
    rej = {"rejects": [{"id": "e", "reason": "purple"}], "downrank": [{"id": "b", "reason": "dull"}, {"id": "f", "reason": "dark"}]}
    audit = {"a": {"flags": ["hull"]}, "c": {"flags": ["hull"]}, "d": {"flags": ["atwater"]}}
    entries, index = P.build(base, extra, rej, audit)
    st = {e["id"]: e["status"] for e in entries}
    assert st == {"a": "usable", "b": "usable_downranked", "c": "excluded_audit", "d": "usable", "e": "excluded_reject", "f": "usable_downranked"}
    assert {r["id"] for r in index} == {"a", "b", "d", "f"}
    assert [e for e in entries if e["id"] == "d"][0]["mass_suspect"]
