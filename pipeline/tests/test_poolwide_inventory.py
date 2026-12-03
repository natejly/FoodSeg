from eval import poolwide_inventory as I


def gt(cat="Apple", inst="apple_1", wt=True, mv=100.0, vg=100.0, w=80.0, ext=(7, 7, 7), bowl=False):
    return {"key": f"{cat}__{inst}", "category": cat, "inst": inst, "food_type": inst, "watertight": wt,
            "mesh_vol": mv if wt else float("nan"), "vol_gt": vg, "weight_g": w, "extent_cm": list(ext), "bowl": bowl}


def test_filter_reasons_pass():
    assert I.filter_reasons(gt())[0] == []


def test_filter_reasons_multiple():
    r, basis, vol = I.filter_reasons(gt(cat="Rice", wt=False, w=1000))
    assert "category_excluded" in r and "not_watertight" in r and "density_out_of_range" in r
    assert basis == "sheet" and vol == 100.0


def test_volume_disagree_and_size():
    r, _, _ = I.filter_reasons(gt(mv=150.0, vg=100.0, ext=(25, 5, 5)))
    assert "volume_disagree_15pct" in r and "too_large_22cm" in r


def test_build_status_and_fixability():
    rows_gt = [gt(), gt(inst="apple_2"), gt(cat="Cucumber", inst="c1", wt=False), gt(cat="Soup", inst="s1")]
    sel = {"selected": [{"key": "Apple__apple_1"}]}
    pool = [{"id": "metafood3d_Apple_apple_1"}]
    split = {"meshes": [{"id": "metafood3d_Apple_apple_1", "split": "train", "status": "usable"}]}
    rej = {"rejects": [], "downrank": []}
    rows = I.build(rows_gt, sel, rej, pool, split, {"metafood3d_Apple_apple_1.v2.npz"})
    for r in rows:
        r["fixability"] = I.fixability(r)
    by = {r["key"]: r for r in rows}
    assert by["Apple__apple_1"]["status"] == "in_pool"
    assert by["Apple__apple_2"]["fixability"] == "add_now_extra_instance"
    assert by["Cucumber__c1"]["fixability"] == "repair_candidate"
    assert by["Soup__s1"]["fixability"] == "not_servable_by_this_generator"
    s = I.summary(rows)
    assert s["in_pool_51"] == 1 and s["repair_candidates"] == 1
