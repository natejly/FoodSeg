"""Opt-in QA checks for plated scenes (stacked, leaning, tilted, touching items): exact-mesh versions of what
qa_geom measures on 2 mm voxels. Enabled with the environment variable QA_PLATING=1 (qa_gate._all_checks) or by
passing `qa_plating.CHECKS` to qa_gate.run_scene(checks=...).

qa_geom B1 / C1 / C4 were written for upright, yaw-only items and are untested for tilted, leaning or stacked ones:
their tolerances are 4 / 6 mm penetration and 6 / 12 mm floating on a 2 mm voxel / sample grid (noise floor about
4 mm), and C4 tests the centre of mass against the xy hull of the contact samples within 4 mm, which says nothing
about contact normals (a leaning item's hull includes its high contact with the neighbour). These checks use the
scans' own meshes at their settled pose (synth.plating_metrics) and the rigid-body rest record:

    P1_mesh_penetration_mm   worst item-item penetration depth (mesh surface sample behind a neighbour's surface)
    P2_rest_drift_mm         worst NET centroid displacement of an item over the final rest window (and rotation, P2_rest_rot_deg)
    P3_floating_mm           worst gap of an item to everything it could rest on (dish or an item)
    P4_plating_record        structure: every item has a plating record; contact graph and support are consistent

The scene's metrics come from `<scene>/plating_metrics.json`, else from `<root>/specs/<sid>/spec.json` (+ meshes, cache
dir from env PLATING_MESH_CACHE) and are written next to the spec as plating_metrics.json.
"""
from __future__ import annotations

import json
import os
from pathlib import Path


from .qa_common import grade, res

PLATING_THRESH: dict = {
    "P1_pen_mm": {"warn": 1.5, "fail": 3.0},     # sampling 1 mm (depth error <= 0.5-1 mm) + CoACD part vs mesh deviation (~1 mm); stated tolerance 1.5 mm
    "P2_drift_mm": {"warn": 1.0, "fail": 3.0},   # mesh_place.REST_DRIFT_MM is 1.5 over 0.2 s
    "P2_rot_deg": {"warn": 1.5, "fail": 5.0},    # mesh_place.REST_ROT_DEG is 2 deg
    "P3_float_mm": {"warn": 2.0, "fail": 5.0},   # 1 mm samples; the plating solver leaves ~0.1-0.5 mm of collision margin
}


def _T(thresh):
    t = dict(PLATING_THRESH)
    if thresh:
        t.update({k: v for k, v in thresh.items() if k in PLATING_THRESH})
    return t


def _spec_dir(scene) -> Path:
    return scene.dir.parent.parent / "specs" / scene.id


def _metrics(scene) -> dict | None:
    if "qa_plating_metrics" in scene._cache:
        return scene._cache["qa_plating_metrics"]
    out = None
    for p in (scene.dir / "plating_metrics.json", _spec_dir(scene) / "plating_metrics.json"):
        if p.exists():
            out = json.loads(p.read_text())
            break
    if out is None:
        sd = _spec_dir(scene)
        if (sd / "spec.json").exists():
            from .plating_metrics import scene_metrics
            spec = json.loads((sd / "spec.json").read_text())
            cache = os.environ.get("PLATING_MESH_CACHE")
            out = scene_metrics(spec, sd, Path(cache) if cache else None, visible=False)
            try:
                (sd / "plating_metrics.json").write_text(json.dumps(out))
            except OSError:
                pass
    scene._cache["qa_plating_metrics"] = out
    return out


def _na(names, msg):
    return {n: res("na", None, None, msg) for n in names}


def check_p1(scene, assets=None, thresh=None):
    t = _T(thresh)
    m = _metrics(scene)
    if m is None:
        return _na(("P1_mesh_penetration_mm",), "no spec / metrics for exact-mesh penetration")
    w = t["P1_pen_mm"]
    r = grade(m["max_penetration_mm"], w["warn"], w["fail"],
              msg=f"worst pair {m['worst_pair']}: {m['max_penetration_mm']:.2f} mm" if m.get("worst_pair") else "no item pair",
              pairs=[p for p in m["pairs"] if p["depth_mm"] > 0][:20])
    if r["status"] != "pass" and m.get("worst_pair"):
        r["items"] = list(m["worst_pair"])
    return {"P1_mesh_penetration_mm": r}


def check_p2(scene, assets=None, thresh=None):
    t = _T(thresh)
    names = ("P2_rest_drift_mm", "P2_rest_rot_deg")
    rest = {k: v for k, v in ((scene.gt or {}).get("provenance") or {}).items() if k.startswith("settle_")}
    if not rest:
        rest = {k: v for k, v in (scene.meta or {}).items() if k.startswith("settle_")}
    if "settle_max_drift_mm" not in rest:
        return _na(names, "no settle_* keys (scene was not settled by a physics engine that records the rest check)")
    d, r = t["P2_drift_mm"], t["P2_rot_deg"]
    return {"P2_rest_drift_mm": grade(rest["settle_max_drift_mm"], d["warn"], d["fail"], msg=f"net drift {rest['settle_max_drift_mm']:.2f} mm over {rest.get('settle_window_s', '?')} s"),
            "P2_rest_rot_deg": grade(rest.get("settle_max_rot_deg", 0.0), r["warn"], r["fail"], msg=f"net rotation {rest.get('settle_max_rot_deg', 0.0):.2f} deg")}


def check_p3(scene, assets=None, thresh=None):
    t = _T(thresh)
    m = _metrics(scene)
    if m is None:
        return _na(("P3_floating_mm",), "no spec / metrics")
    per = []
    for it in m["items"]:
        gap = min(it["dish_gap_mm"], it["min_gap_to_items_mm"])
        per.append({"id": it["id"], "name": it["name"], "gap_mm": gap})
    w = per and max(per, key=lambda r: r["gap_mm"])
    f = t["P3_float_mm"]
    r = grade(w["gap_mm"] if w else 0.0, f["warn"], f["fail"], msg=f"item {w['id']} {w['name']} {w['gap_mm']:.2f} mm from its nearest support" if w else "no items", per_item=per)
    if r["status"] != "pass" and w:
        r["items"] = [p["id"] for p in per if p["gap_mm"] > f["warn"]]
    return {"P3_floating_mm": r}


def check_p4(scene, assets=None, thresh=None):
    m = _metrics(scene)
    if m is None:
        return _na(("P4_plating_record",), "no spec / metrics")
    sd = _spec_dir(scene)
    problems = []
    try:
        spec = json.loads((sd / "spec.json").read_text())
    except (OSError, ValueError):
        spec = None
    if spec is not None and "plating" in spec:
        have = {r["id"] for r in spec["plating"]["items"]}
        want = {int(i["id"]) for i in spec["items"]}
        if have != want:
            problems.append(f"plating record covers {sorted(have)} but the scene has {sorted(want)}")
    for it in m["items"]:
        if it["support"] == "floating":
            problems.append(f"item {it['id']} floating")
        if it["touching"] != (it["n_contacts"] > 0):
            problems.append(f"item {it['id']} contact flags inconsistent")
        if it["support"] == "item" and not it["touching"]:
            problems.append(f"item {it['id']} supported by an item without contact")
    return {"P4_plating_record": res("fail" if problems else "pass", len(problems), 0, "; ".join(problems) if problems else "contact graph and support consistent",
                                     n_touching_pairs=m["n_touching_pairs"], n_stacked=m["n_stacked"], n_leaning=m["n_leaning"])}


CHECKS = [check_p1, check_p2, check_p3, check_p4]
for _f, _n in ((check_p1, ("P1_mesh_penetration_mm",)), (check_p2, ("P2_rest_drift_mm", "P2_rest_rot_deg")),
               (check_p3, ("P3_floating_mm",)), (check_p4, ("P4_plating_record",))):
    _f.names = _n
