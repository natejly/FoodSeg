"""Held-out procedural food generators for the v5 plated benchmark (`synth.batch --v5-foods`).

The 820 training scenes (and v3 / v4 / fresh held-out) drew every procedural soft food from the same 48 named generators
(34 heap fills, 8 toppings, 6 leafy greens; eval.v5_split inventory: 100% of held-out procedural items shared a name with
training). These are 23 fills, 3 toppings and 3 greens that never appeared in training: new colour, texture group,
consistency class, MPM constitutive parameters, scattered pieces, bulk density, and new meal templates built from them.
What is shared with training is the geometry CODE (heap `piece`, `topping`, `leaves`) and the five consistency classes of
synth.looks; a novel geometry family would be a further step. `enable()` swaps the pools in place (opt-in; importing this
module changes nothing, so default generation stays bit-identical) and removes the Nutrition5k-dish source of synth.meals.
"""
from __future__ import annotations

# name, linear RGB, roughness, consistency kind, texture group (synth.food_textures) or None, bulk density g/mL
FILLS = [
    ("bulgur", (0.62, 0.46, 0.22), 0.70, "grain", "rice", 0.72), ("farro", (0.52, 0.38, 0.20), 0.70, "grain", "rice", 0.74),
    ("orzo", (0.86, 0.74, 0.46), 0.60, "grain", "pasta", 0.80), ("wild rice", (0.14, 0.10, 0.07), 0.60, "grain", "rice", 0.78),
    ("cauliflower rice", (0.88, 0.87, 0.80), 0.75, "grain", "rice", 0.45),
    ("grits", (0.88, 0.78, 0.50), 0.50, "porridge", "cottage", 1.00), ("rice pudding", (0.92, 0.88, 0.78), 0.40, "porridge", "cottage", 1.05),
    ("cream of wheat", (0.90, 0.84, 0.68), 0.45, "porridge", "cottage", 1.00),
    ("baba ganoush", (0.50, 0.38, 0.22), 0.45, "puree", "mash", 1.00), ("sweet potato mash", (0.85, 0.42, 0.10), 0.50, "puree", "mash", 1.00),
    ("pea puree", (0.35, 0.55, 0.15), 0.45, "puree", "applesauce", 1.03), ("cottage cheese", (0.94, 0.93, 0.88), 0.50, "puree", "cottage", 0.95),
    ("applesauce", (0.85, 0.70, 0.40), 0.40, "puree", "applesauce", 1.04),
    ("beef stew", (0.30, 0.14, 0.06), 0.35, "liquid", "stew", 1.00), ("tikka masala", (0.72, 0.26, 0.06), 0.30, "liquid", "stew", 1.02),
    ("chana masala", (0.55, 0.30, 0.08), 0.40, "liquid", "stew", 0.98), ("ratatouille", (0.42, 0.13, 0.06), 0.40, "liquid", "stew", 0.90),
    ("minestrone", (0.60, 0.25, 0.08), 0.20, "liquid", "soup", 1.00), ("chicken noodle soup", (0.80, 0.62, 0.25), 0.15, "liquid", "soup", 1.00),
    ("borscht", (0.50, 0.05, 0.10), 0.20, "liquid", "soup", 1.02),
    ("shakshuka", (0.60, 0.15, 0.05), 0.50, "curd", "stew", 0.95), ("tofu scramble", (0.95, 0.85, 0.40), 0.55, "curd", "omelet", 0.95),
    ("ricotta", (0.95, 0.94, 0.90), 0.50, "curd", "cottage", 1.05),
]
TOPPINGS = [("tzatziki", (0.90, 0.92, 0.82), 0.30, "puree", "applesauce", 1.02), ("teriyaki sauce", (0.25, 0.12, 0.04), 0.20, "liquid", "stew", 1.12),
            ("bechamel", (0.92, 0.88, 0.75), 0.30, "puree", "applesauce", 1.03)]
GREENS = [("bok choy", (0.30, 0.50, 0.15), 0.50, None, None, 0.14), ("romaine", (0.35, 0.55, 0.15), 0.50, None, None, 0.15),
          ("watercress", (0.12, 0.30, 0.06), 0.45, None, None, 0.13)]
BOWL_ONLY = ("minestrone", "chicken noodle soup", "borscht", "rice pudding", "cream of wheat", "grits")
SOUPS = ("minestrone", "chicken noodle soup", "borscht")
# MPM constitutive parameters, deliberately off the training values (synth.looks.PHYSICS)
PHYSICS = {
    **{n: {"model": "sand", "E": e, "nu": 0.3, "rho": 800, "phi_deg": phi} for n, e, phi in
       (("bulgur", 5e4, 36), ("farro", 7e4, 40), ("orzo", 5.5e4, 33), ("wild rice", 6.5e4, 41), ("cauliflower rice", 4e4, 35))},
    **{n: {"model": "fluid", "K": 4e4, "visc": v, "rho": 1050} for n, v in (("grits", 14.0), ("rice pudding", 8.0), ("cream of wheat", 12.0))},
    **{n: {"model": "plastic", "E": 2.5e4, "nu": 0.35, "rho": 1050, "theta_c": c, "theta_s": c / 3} for n, c in
       (("baba ganoush", 0.010), ("sweet potato mash", 0.014), ("pea puree", 0.011), ("cottage cheese", 0.018), ("applesauce", 0.009),
        ("tzatziki", 0.008), ("bechamel", 0.007), ("ricotta", 0.016), ("shakshuka", 0.014), ("tofu scramble", 0.02))},
    **{n: {"model": "plastic", "E": 2.2e4, "nu": 0.4, "rho": 1070, "theta_c": c, "theta_s": c / 3} for n, c in
       (("beef stew", 0.018), ("tikka masala", 0.013), ("chana masala", 0.015), ("ratatouille", 0.017))},
    **{n: {"model": "fluid", "K": 4e4, "visc": v, "rho": 1020} for n, v in (("minestrone", 0.5), ("chicken noodle soup", 0.35), ("borscht", 0.6))},
    "teriyaki sauce": {"model": "fluid", "K": 4e4, "visc": 3.0, "rho": 1100},
}
PIECES = {   # (shape, per m^2, L x W x H mm, colour or None, sunk fraction); shapes as synth.looks.PIECES
    "bulgur": [("quinoa", 3e5, (1.9, 1.9, 1.2), None, 0.3)], "farro": [("rice", 6e4, (7, 3.2, 2.6), None, 0.35)],
    "orzo": [("rice", 7e4, (9, 3, 2.5), None, 0.3)], "wild rice": [("rice", 6e4, (10, 1.8, 1.6), None, 0.3)],
    "cauliflower rice": [("quinoa", 2.5e5, (2.6, 2.6, 1.6), None, 0.3)],
    "beef stew": [("chunk", 5e3, (18, 13, 10), (0.22, 0.1, 0.05), 0.5), ("cube", 3e3, (9, 9, 9), (0.8, 0.4, 0.08), 0.45)],
    "tikka masala": [("chunk", 5e3, (15, 11, 9), (0.55, 0.22, 0.07), 0.55)],
    "chana masala": [("pea", 9e3, (9, 9, 9), (0.62, 0.42, 0.15), 0.45)],
    "ratatouille": [("cube", 8e3, (10, 8, 6), (0.12, 0.05, 0.03), 0.4), ("cube", 5e3, (9, 9, 6), (0.55, 0.08, 0.03), 0.4)],
    "minestrone": [("pea", 4e3, (7, 7, 7), (0.18, 0.4, 0.06), 0.4), ("cube", 5e3, (8, 8, 6), (0.8, 0.3, 0.05), 0.4), ("macaroni", 3e3, (12, 5, 5), None, 0.4)],
    "chicken noodle soup": [("noodle", 9e3, (60, 2.4, 2.4), (0.9, 0.78, 0.4), 0.4), ("cube", 1.5e3, (9, 9, 7), (0.85, 0.7, 0.45), 0.4)],
    "borscht": [("cube", 3e3, (8, 8, 6), (0.45, 0.04, 0.08), 0.4)],
}
OPTICS_CLASS = {"grits": "starchy", "rice pudding": "milky", "cream of wheat": "starchy", "tzatziki": "creamy", "bechamel": "creamy"}


def _T(name, cuisine, dish="any", heap=(), toppings=(), greens=(), p_greens=0.0, pile=(), p_pile=0.0, scans=(), layout=None, top=None):
    return dict(name=name, cuisine=cuisine, dish=dish, heap=list(heap), toppings=list(toppings), greens=list(greens), p_greens=p_greens,
                pile=list(pile), p_pile=p_pile, scans=list(scans), layout=layout, top=top)


# scans: categories of the held-out NV-3D pools (chicken leg, meatloaf, carrot, egg, shrimp, sushi roll, rice ball ...); unmatched ones are dropped
TEMPLATES = [
    _T("grain bowl v5", "modern", "bowl", heap=[(["bulgur", "farro", "wild rice", "cauliflower rice"], 1), (["ratatouille", "chana masala", "baba ganoush"], 0.8)],
       toppings=["tzatziki"], greens=["romaine", "bok choy"], p_greens=0.5, scans=[(["chicken", "shrimp"], 0.6)]),
    _T("orzo plate v5", "mediterranean", "plate", heap=[(["orzo"], 1), (["ratatouille", "shakshuka"], 0.8)], toppings=["bechamel", "tzatziki"],
       scans=[(["meatloaf", "chicken"], 0.6)]),
    _T("stew supper v5", "western dinner", "bowl", heap=[(["beef stew"], 1), (["sweet potato mash", "grits"], 0.6)], greens=["watercress"], p_greens=0.3),
    _T("tikka plate v5", "south asian", "plate", heap=[(["tikka masala", "chana masala"], 1), (["cauliflower rice", "bulgur"], 0.8)], greens=["bok choy"], p_greens=0.2,
       scans=[(["chicken"], 0.5)], layout=["sides", "layers"]),
    _T("soup bowl v5", "western lunch", "bowl", heap=[(["minestrone", "chicken noodle soup", "borscht"], 1)], toppings=["tzatziki"], scans=[(["egg", "carrot"], 0.3)]),
    _T("porridge v5", "western breakfast", "bowl", heap=[(["grits", "cream of wheat", "rice pudding"], 1)], pile=["blueberries", "strawberry"], p_pile=0.5),
    _T("brunch plate v5", "western breakfast", "plate", heap=[(["tofu scramble", "shakshuka"], 1), (["grits", "sweet potato mash"], 0.6)], scans=[(["egg", "sausage"], 0.5)]),
    _T("breakfast cheese v5", "western breakfast", "bowl", heap=[(["cottage cheese", "ricotta"], 1), (["applesauce"], 0.7)], pile=["blueberries", "strawberry"], p_pile=0.6),
    _T("meze v5", "middle eastern", "plate", heap=[(["baba ganoush"], 1), (["bulgur", "farro"], 0.7), (["pea puree"], 0.4)], scans=[(["meatloaf", "carrot"], 0.5)]),
    _T("teriyaki plate v5", "east asian", "plate", heap=[(["cauliflower rice", "wild rice"], 1)], toppings=["teriyaki sauce"], greens=["bok choy"], p_greens=0.6,
       scans=[(["shrimp", "chicken"], 0.8), (["sushi roll", "rice ball"], 0.4)]),
    _T("meat and mash v5", "western dinner", "plate", heap=[(["sweet potato mash", "pea puree"], 0.9), (["farro", "bulgur"], 0.5)], toppings=["bechamel"],
       scans=[(["meatloaf", "chicken"], 0.9), (["carrot"], 0.4)]),
    _T("grain and curry plate v5", "modern", "plate", heap=[(["orzo", "farro"], 0.8), (["chana masala", "tikka masala"], 0.8)], greens=["romaine", "watercress"], p_greens=0.5),
]


def enable() -> None:
    """Swap the procedural pools of synth.spec_hard / synth.meals / synth.looks / synth.density for the v5 generators, in place."""
    from . import density, looks, meals, spec_hard as S
    S.FILLS = [(n, c, r) for n, c, r, *_ in FILLS]
    S.FILL_BY_NAME = {f[0]: f for f in S.FILLS}
    S.TOPPINGS = [(n, c, r) for n, c, r, *_ in TOPPINGS]
    S.GREENS = [(n, c, r) for n, c, r, *_ in GREENS]
    meals.TEMPLATES[:] = TEMPLATES
    meals.SOURCE_P.clear(); meals.SOURCE_P.update({"template": 0.75, "random": 0.25})      # no Nutrition5k dishes: their fills are the old ones
    for s in (meals.BOWL_ONLY, S.BOWL_ONLY):
        s.update(BOWL_ONLY)
    for n, c, r, kind, tex, rho in FILLS + TOPPINGS + GREENS:
        if kind:
            looks.KIND[n] = kind
        if tex:
            looks.TEX[n] = (tex, 0.7 if tex == "rice" else 1.0)
        density.DENSITY[n] = rho
    looks.PHYSICS_BY_NAME.update(PHYSICS)
    looks.PIECES.update(PIECES)
    looks.OPTICS_OF.update(OPTICS_CLASS)
    looks.SOUPS = tuple(looks.SOUPS) + SOUPS
