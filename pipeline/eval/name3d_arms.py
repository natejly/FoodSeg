"""Prompts, size text, votes and arm definitions of the name3d study (docs/NAME_3D.md).  No foodscan / scipy import: runs on the cluster in the vLLM env.

Building blocks per instance, given a VIEWSET (c4 = the crop-naming study's 4 views, n1 / n3 / n5 = the first k views of the 3D view selection) and a TEXT flag
(T0 none, T1 measured size text):
    OJ   open joint call (all views of the set in one prompt)         OS_v  open single-view call, one per view
    L30  a30 shortlist from the open names (joint + singles), exactly the crop-naming recipe (bge-large over the table vocabulary)
    CJ   closed joint call over L30                                    CS_v  closed single-view call over L30, one per view
Answers per instance:  Oj  Osc (crop-naming vote over joint + singles)  Cj  Cmaj / Carea (vote over the CS_v answers; majority / weighted by the view score)
Omaj / Oarea (the same votes over the open single-view names).   B0 = c4.T0.Cj  (the frozen crop-naming configuration, C-dim-a30).
"""
from __future__ import annotations

from collections import Counter

from eval import cropname_arms as A

# prism -> volume factors per shape word, fitted ONCE on the 122 DEV GT items (median GT volume / prism volume of the reconstruction); results/name3d/geom_vs_gt_dev.csv
VOL_C = {"round": 0.527, "elongated": 0.464, "flat": 1.071, "pile": 0.541}

SIZE_NOTE = ("Measured from a 3D reconstruction of the scene (metric, from a LiDAR depth scan): this item is about {h} cm tall, {l} cm long and {w} cm wide at its "
             "footprint, with a volume of about {v} mL; its overall shape is {shape}. Use these real-world sizes to separate look-alike foods (for example cherry tomato "
             "vs tomato, meatball vs falafel, bread roll vs loaf), but judge what the food is from the images.")

SCENE_SIZES_PROMPT = (
    "The {n} image(s) show the same plate from different viewpoints. Each food item is outlined in a colour and carries a number. {sizes}"
    "Name every numbered item with the MOST SPECIFIC common English name a diner would use ('kiwi', 'sweet potato', 'grilled chicken breast', 'chicken nugget'), "
    "never a category word such as 'fruit', 'vegetable', 'meat' or 'food'. Name each item itself, not the plate. Foods that go together on a plate can help you "
    "decide between look-alike foods; judge what each food is from the images. The lighting and colours of the photos may be unusual. Do not explain. "
    "Answer with JSON only: {{\"items\": [{{\"id\": int, \"name\": str}}]}}")
SCENE_SIZES_NOTE = "A 3D reconstruction of the scene (metric, from a LiDAR depth scan) measured these real-world sizes: {lines}. "


def _r(x: float, step: float) -> float:
    return round(round(x / step) * step, 6)


def size_text(g: dict | None) -> str:
    """The SIZE_NOTE of one instance (None if the reconstruction gave no geometry)."""
    if not g:
        return ""
    v = g["prism_ml"] * VOL_C.get(g["shape"], VOL_C["pile"])
    v = _r(v, 5 if v < 100 else 10) if v >= 5 else round(v)
    return SIZE_NOTE.format(h=f"{g['height_cm']:.1f}", l=f"{g['long_cm']:.1f}", w=f"{g['short_cm']:.1f}", v=f"{v:.0f}", shape=g["shape"])


def size_line(key, g: dict | None) -> str:
    if not g:
        return f"item {key}: no measurement"
    v = g["prism_ml"] * VOL_C.get(g["shape"], VOL_C["pile"])
    v = _r(v, 5 if v < 100 else 10) if v >= 5 else round(v)
    return f"item {key}: {g['height_cm']:.1f} cm tall, {g['long_cm']:.1f} x {g['short_cm']:.1f} cm footprint, about {v:.0f} mL, {g['shape']}"


def how(variant: str, text: str) -> str:
    """The `how` slot of the crop-naming prompts (OPEN_PROMPT / CLOSED_PROMPT), with the size text appended when given."""
    return A.HOW[variant] + (" " + text if text else "")


def open_task(images, text: str = "", variant: str = "dim"):
    return (images, A.OPEN_PROMPT.format(n=len(images), how=how(variant, text)), A.open_schema())


def closed_task(images, cands: list[str], text: str = "", variant: str = "dim"):
    return (images, A.CLOSED_PROMPT.format(n=len(images), how=how(variant, text), cands="; ".join(cands)), A.closed_schema(cands))


def wvote(names: list[str | None], weights: list[float]) -> str | None:
    """Weighted majority over normalised names (A._n); weights default to equal; ties go to the name of the earliest (best-ranked) view."""
    best, tot, first = None, {}, {}
    for i, (n, w) in enumerate(zip(names, weights)):
        if not n:
            continue
        k = A._n(n)
        tot[k] = tot.get(k, 0.0) + float(w)
        first.setdefault(k, (i, n))
    if not tot:
        return None
    m = max(tot.values())
    top = [k for k, v in tot.items() if v >= m - 1e-12]
    best = min(top, key=lambda k: first[k][0])
    return first[best][1]


def shortlist_queries(joint: str | None, singles: list[str | None]):
    """Weighted open names of one instance, exactly as cropname_run: share of the answers (joint + singles) per cleaned name."""
    ans = [x for x in [joint] + list(singles) if x]
    return [(q, c / max(len(ans), 1)) for q, c in Counter(A.clean_name(a) for a in ans).items()]


def scene_size_prompt(n_img: int, lines: list[str] | None) -> str:
    sizes = SCENE_SIZES_NOTE.format(lines="; ".join(lines)) if lines else ""
    return SCENE_SIZES_PROMPT.format(n=n_img, sizes=sizes)


VIEWSETS = ("c4", "n1", "n3", "n5")
TEXTS = ("T0", "T1")
ARM_B0 = "c4.T0.Cj"


def arm_label(vs: str, t: str, ans: str) -> str:
    return f"{vs}.{t}.{ans}"


# pre-declared arm families (docs/NAME_3D.md section 5); all compared with B0 of the same model and condition
FAMILY_A = ["n1.T0.Cj", "n3.T0.Cj", "n5.T0.Cj", "n3.T0.Cmaj", "n3.T0.Carea", "n5.T0.Cmaj", "n5.T0.Carea"]
FAMILY_B = ["c4.T1.Cj"]
FAMILY_C = [f"C2.{src}.k5.K{K}.{t}" for src in ("R", "Q", "U") for K in (10, 30) for t in ("T0", "T1")]
FAMILY_F3 = [f"F3.{vs}.{t}" for vs in ("c4", "n5") for t in ("T0", "T1")]            # diagnostic: the truth is put on the list (not deployable, not in the Holm set)
Q_LAMBDAS = (0.25, 0.5, 1.0)
FAMILY_D = ["S0.open", "S1.open", "S0.closed", "S1.closed", "D.uni3d"]
FAMILY_G = ["G1.img", "G1.vlm", "G1.both"]          # sequential Bayesian view fusion (docs/NAME_3D.md A4)


def volume_ml(g: dict) -> float:
    return g["prism_ml"] * VOL_C.get(g["shape"], VOL_C["pile"])


def size_phrase(g: dict | None) -> str | None:
    """Short text of the measured size / shape for the TEXT side of the retrieval query (arm C, query variant Q); tiers by volume: < 25 mL small, < 60 medium,
    < 120 large, else very large (cut points fixed here, at the DEV GT volume quartiles 28 / 58 mL rounded)."""
    if not g:
        return None
    v = volume_ml(g)
    tier = "small" if v < 25 else "medium" if v < 60 else "large" if v < 120 else "very large"
    return {"flat": f"a {tier}, flat, slice-like piece of food", "round": f"a {tier}, round piece of food",
            "elongated": f"a {tier}, elongated piece of food", "pile": f"a pile of {tier} pieces of food"}.get(g["shape"], f"a {tier} piece of food")


def interleave(a: list[str], b: list[str], K: int) -> list[str]:
    """Alternate the two ranked lists (a first), skip names already taken (normalised), stop at K."""
    out, seen = [], set()
    for x, y in zip(a + [None] * max(0, len(b) - len(a)), b + [None] * max(0, len(a) - len(b))):
        for z in (x, y):
            if z and A._n(z) not in seen and len(out) < K:
                seen.add(A._n(z))
                out.append(z)
    return out
