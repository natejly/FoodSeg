"""E1: simulated user hints and clarification questions on single MetaFood3D items, CPU only (see results/user_hints/E1_PREREG.md).

    cd pipeline && python -m eval.user_hints.e1 [--out ../results/user_hints/e1]

Re-prices the stored F carved volume (resume_mass/items_F.json) under a simulated user's answers; the pipeline itself is unchanged.
Pricing = the main path's calls (`eval.mass_budget.mass_for` = estimate_mass on the stored volume; `nutrition.local_per100g`, `generic_per100g`).
Everything under "FROZEN" is fixed by the pre-registration and must not be tuned after the first scoring run.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import zlib
from pathlib import Path

import numpy as np

from eval.honest_metric import boot_median
from eval.mass_budget import kcal_pg, mass_for
from eval.mf3d_e2e_report import toks
from eval.mf3d_naming_report import cat_of
from eval.synthstack_report import N_BOOT, boot
from foodscan.naming import GENERIC
from foodscan.nutrition import fndds_by_code, fndds_per100g, generic_per100g, local_per100g

ROOT = Path(__file__).resolve().parents[3]
E2E = ROOT / "results" / "metafood3d" / "e2e"
MB = ROOT / "results" / "error_budget" / "mass"
UH = ROOT / "results" / "user_hints"
NAMES_DIR = E2E / "runs/naming_v2/exp/q8/crop_vote/names/orbit"

# ---------------------------------------------------------------- FROZEN simulator parameters
MASTER_SEED = 20261130
N_SEEDS = 5
PROFILES = {"LOW": 0.5, "MED": 1.0, "HIGH": 1.5}                    # multiplier on every rate and on the portion sigma
NAME_RATES = {"omit": 0.10, "generic": 0.25, "synonym": 0.20, "wrong": 0.05}   # MED; exact = remainder (0.40)
CONFIRM_DK = 0.10                                                    # "don't know" on a yes/no question
PORTION_DK = 0.20
PORT_REF_G, PORT_SLOPE, PORT_SIGMA = 150.0, 0.8, 0.34                # hint ln g = ln REF + SLOPE (ln w - ln REF) + N(0, SIGMA), then snapped to GRID
PORT_GRID = np.array([10, 15, 20, 30, 45, 60, 85, 110, 140, 170, 200, 250, 300, 400, 500, 650, 800], float)
SIGMA_PIPE = 0.40                                                    # pipeline mass ln-error sd assumed by the log-space blend (MASS_BUDGET s.2a RMS table error)
W_HINT = SIGMA_PIPE ** 2 / (SIGMA_PIPE ** 2 + PORT_SIGMA ** 2)       # precision weight of the hint (the system does not know the profile)
QS = ("confirm", "name", "portion")                                  # canonical question order; ingredients / top-k / count dropped (no data, see PREREG)
Q_SCORE = {"portion": 0.4, "confirm_reach": 0.5, "name_reach": 1.0}  # ask score = P(wrong) x kcal share (1, single item) x reach; portion is a flat 0.4
# name table: oracle name -> (coarse class, generic word a user might say, a natural variant). Hand written once, without opening the density table.
NAMES = {
    "apple": ("fruit", "fruit", "red apple"), "applesauce": ("sauce", "sauce", "apple puree"), "asparagus": ("veg", "vegetable", "asparagus spears"),
    "avocado": ("fruit", "fruit", "avocado half"), "bacon": ("meat", "meat", "bacon strips"), "bagel": ("bread", "bread", "plain bagel"),
    "baked potato": ("potato", "potato", "jacket potato"), "banana": ("fruit", "fruit", "ripe banana"), "beans": ("veg", "beans", "baked beans"),
    "bell pepper": ("veg", "vegetable", "capsicum"), "biscuits": ("bread", "bread", "buttermilk biscuit"), "breaded fish": ("fish", "fish", "fish fillet"),
    "broccoli": ("veg", "vegetable", "broccoli florets"), "brownies": ("dessert", "dessert", "chocolate brownie"), "burger": ("sandwich", "sandwich", "hamburger"),
    "burrito": ("sandwich", "wrap", "bean burrito"), "cabbage": ("veg", "vegetable", "cooked cabbage"), "cake": ("dessert", "dessert", "slice of cake"),
    "carrot": ("veg", "vegetable", "carrot sticks"), "cauliflower": ("veg", "vegetable", "cauliflower florets"), "cereal bars": ("snack", "snack", "granola bar"),
    "chicken breast": ("poultry", "chicken", "grilled chicken"), "chicken nugget": ("poultry", "chicken", "nuggets"), "chicken tender": ("poultry", "chicken", "chicken strips"),
    "chicken thighs": ("poultry", "chicken", "chicken thigh"), "chicken wings": ("poultry", "chicken", "wings"), "chocolate": ("dessert", "candy", "chocolate bar"),
    "cinnamon roll": ("bread", "pastry", "cinnamon bun"), "coleslaw": ("salad", "salad", "slaw"), "cookies": ("dessert", "dessert", "chocolate chip cookie"),
    "corn dog": ("sandwich", "snack", "corndog"), "corn stick": ("bread", "bread", "cornbread"), "cottage cheese": ("dairy", "dairy", "cottage cheese curds"),
    "crab": ("fish", "seafood", "crab meat"), "crab cake": ("fish", "seafood", "crab patty"), "croissant": ("bread", "pastry", "buttery croissant"),
    "cucumber": ("veg", "vegetable", "cucumber slices"), "doughnut": ("dessert", "pastry", "donut"), "edamame": ("veg", "beans", "soybeans"),
    "egg": ("egg", "egg", "boiled egg"), "falafel": ("snack", "snack", "chickpea balls"), "frankfurter sandwich": ("sandwich", "sandwich", "hot dog"),
    "french fry": ("potato", "potato", "fries"), "french toast": ("bread", "bread", "toasted bread with egg"), "fried egg": ("egg", "egg", "sunny side up egg"),
    "fried rice": ("grain", "rice", "egg fried rice"), "grapes": ("fruit", "fruit", "grape"), "green beans": ("veg", "vegetable", "string beans"),
    "guacamole": ("sauce", "dip", "avocado dip"), "gyoza": ("snack", "dumplings", "potstickers"), "hashbrown": ("potato", "potato", "hash browns"),
    "ice cream": ("dessert", "dessert", "ice cream scoop"), "kiwi": ("fruit", "fruit", "kiwifruit"), "lasagna": ("grain", "pasta", "lasagne"),
    "lobster": ("fish", "seafood", "lobster tail"), "mac": ("grain", "pasta", "mac and cheese"), "mango": ("fruit", "fruit", "mango slices"),
    "mashed potato": ("potato", "potato", "mashed potatoes"), "meatloaf": ("meat", "meat", "meat loaf"), "melons": ("fruit", "fruit", "cantaloupe"),
    "muffin": ("bread", "bread", "blueberry muffin"), "nachos": ("snack", "snack", "tortilla chips with cheese"), "nutrition bars": ("snack", "snack", "protein bar"),
    "omelet": ("egg", "egg", "omelette"), "onion": ("veg", "vegetable", "onion rings"), "pancake": ("bread", "bread", "pancakes"),
    "papaya": ("fruit", "fruit", "pawpaw"), "pasta mixed dishes": ("grain", "pasta", "spaghetti"), "peach": ("fruit", "fruit", "peach slices"),
    "peanut butter and jelly sandwiches": ("sandwich", "sandwich", "pb&j"), "peanuts": ("snack", "nuts", "roasted peanuts"), "pie": ("dessert", "dessert", "fruit pie"),
    "pineapple": ("fruit", "fruit", "pineapple chunks"), "pizza": ("sandwich", "pizza", "pizza slice"), "pork chop": ("meat", "meat", "pork"),
    "pork rib": ("meat", "meat", "ribs"), "pudding": ("dessert", "dessert", "custard"), "quesadilla": ("sandwich", "wrap", "cheese quesadilla"),
    "quickbread": ("bread", "bread", "banana bread"), "rice": ("grain", "grain", "white rice"), "salmon grill": ("fish", "fish", "grilled salmon"),
    "sandwich": ("sandwich", "sandwich", "deli sandwich"), "sausages": ("meat", "meat", "sausage links"), "shrimp": ("fish", "seafood", "prawns"),
    "soup": ("soup", "meal", "bowl of soup"), "steak": ("meat", "meat", "beef steak"), "stew beef": ("soup", "stew", "beef stew"),
    "strawberry": ("fruit", "fruit", "strawberries"), "sushi": ("fish", "rice dish", "sushi rolls"), "sweet potato": ("potato", "potato", "yam"),
    "taco": ("sandwich", "wrap", "tacos"), "tofu": ("other", "protein", "bean curd"), "tomato": ("veg", "vegetable", "tomatoes"),
    "tomato slice": ("veg", "vegetable", "sliced tomato"), "tortilla": ("bread", "bread", "flour tortilla"), "tortilla chips": ("snack", "snack", "corn chips"),
    "tuna salad": ("salad", "salad", "tuna"), "waffle": ("bread", "bread", "waffles"), "whole chicken": ("poultry", "chicken", "roast chicken"),
    "yeast bread": ("bread", "bread", "white bread"), "yogurt": ("dairy", "dairy", "yoghurt"),
}
# ---------------------------------------------------------------- end FROZEN


def rng_for(key: str, q: int, seed: int) -> np.random.Generator:
    return np.random.default_rng([MASTER_SEED, zlib.crc32(key.encode()), q, seed])


def load(keys=None, cfg: str = "F") -> list[dict]:
    """One record per non-bowl MF3D object: stored carved volume + footprint + height (F run), GT, stored VLM top name and its vote share."""
    recs = []
    for r in json.loads((MB / "items_F.json").read_text()):
        if r["set"] != "mf3d" or r["cfg"] != cfg or not r["items"] or (keys is not None and r["key"] not in keys):
            continue
        g = json.loads((E2E / "gt" / r["key"] / "gt.json").read_text())
        if g["bowl"]:
            continue
        it = max(r["items"], key=lambda i: i.get("volume_envelope_ml") or 0)
        nf = NAMES_DIR / f"{r['key']}.json"
        nj = json.loads(nf.read_text()) if nf.exists() else {}
        names, items = nj.get("names", []), nj.get("items", [])
        carved = it.get("volume_carved_ml")
        carved = it["volume_ml"] if carved is None else carved
        rec = dict(key=r["key"], cat=g["category"], w=float(g["weight_g"]), V=float(g["vol_gt"]), kcal=float(g["kcal"]), fndds=g.get("fndds"),
                   carved=carved, fp=it.get("footprint_cm2"), hh=it.get("height_mm"), name_o=it["name"], name_v=names[0] if names else "food",
                   votes=float(items[0].get("votes", 0.5)) if items else 0.5)
        ct = toks(cat_of(r["key"])) | toks(r["key"].split("__")[1])
        rec["tok_gt"] = ct
        rec["p_wrong"] = p_wrong(rec)
        recs.append(rec)
    return recs


def eff(name: str) -> str:
    """The main path treats a generic word (naming.GENERIC) as an unnamed item."""
    return "food" if name.lower().strip() in GENERIC else name


def name_ok(rec, name: str) -> bool:
    return bool(toks(name) & rec["tok_gt"])


def p_wrong(rec) -> float:
    """Ask-score input from stored signals only (never GT): vote share of the top VLM name, generic/empty name, density-table miss."""
    if eff(rec["name_v"]) == "food":
        return 1.0
    p = 1.0 - rec["votes"]
    m = mass_for(rec["name_v"], rec["carved"], rec["fp"], rec["hh"])
    return max(p, 0.7) if m.get("mass_confidence", 1.0) <= 0.35 else p


def price(rec, name: str, vol: float, hint_g: float | None = None) -> tuple[float, float]:
    """(mass g, kcal) of the item under `name` at volume `vol`; hint_g blended in log space with weight W_HINT. Main-path nutrition convention."""
    n = eff(name)
    m = mass_for(n, vol, rec["fp"], rec["hh"])["mass_g"]
    if hint_g:
        m = math.exp(W_HINT * math.log(hint_g) + (1 - W_HINT) * math.log(m))
    per = generic_per100g() if n == "food" else (local_per100g(n) or generic_per100g())
    return m, m * per["kcal"] / 100.0


def code_hit(rec, name: str):
    """FNDDS top-1 retrieval of the dataset's own food code by the lexical matcher alone; None when the code is not in the local table / name generic."""
    if not rec["fndds"] or fndds_by_code(rec["fndds"]) is None:
        return None
    n = eff(name)
    f = None if n == "food" else fndds_per100g(n)
    return float(f is not None and str(f["food_code"]) == str(int(rec["fndds"])))


# ---------------------------------------------------------------- simulated user
def draw_name(rec, seed: int, s: float):
    """('omit'|'generic'|'synonym'|'wrong'|'exact', text or None). Rates x s, exact is the remainder."""
    rng = rng_for(rec["key"], 1, seed)
    u = rng.random()
    cls, gen, syn = NAMES.get(rec["name_o"], ("other", "food", rec["name_o"]))
    c = 0.0
    for kind in ("omit", "generic", "synonym", "wrong"):
        c += NAME_RATES[kind] * s
        if u < c:
            break
    else:
        kind = "exact"
    if kind == "omit":
        return kind, None
    if kind == "generic":
        return kind, gen
    if kind == "synonym":
        return kind, syn
    if kind == "wrong":
        cand = sorted(n for n, v in NAMES.items() if v[0] == cls and n != rec["name_o"] and not name_ok(rec, n))
        if not cand:
            cand = sorted(n for n in NAMES if n != rec["name_o"] and not name_ok(rec, n))
        return kind, cand[int(rng.integers(len(cand)))]
    return kind, rec["name_o"]


def draw_portion(rec, seed: int, s: float):
    rng = rng_for(rec["key"], 2, seed)
    dk = rng.random() < PORTION_DK * s
    z = rng.normal()
    if dk:
        return None
    ln = math.log(PORT_REF_G) + PORT_SLOPE * (math.log(rec["w"]) - math.log(PORT_REF_G)) + PORT_SIGMA * s * z
    return float(PORT_GRID[np.argmin(np.abs(np.log(PORT_GRID) - ln))])


def draw_confirm_dk(rec, seed: int, s: float) -> bool:
    return bool(rng_for(rec["key"], 0, seed).random() < CONFIRM_DK * s)


def answers(rec, seed: int, s: float) -> dict:
    return dict(name=draw_name(rec, seed, s), portion=draw_portion(rec, seed, s), confirm_dk=draw_confirm_dk(rec, seed, s))


def new_state(rec) -> dict:
    return dict(name=rec["name_v"], user_named=False, verified=False, denied=False, hint=None, asked=[])


def ask(rec, st: dict, q: str, ans: dict) -> None:
    """Apply one simulated answer in place. Confirm asks about the CURRENT name only while it is the VLM's; 'no' leaves the item unnamed ('food')."""
    st["asked"].append(q)
    if q == "name" and ans["name"][1] is not None:
        st.update(name=ans["name"][1], user_named=True)
    elif q == "confirm" and not st["user_named"] and not ans["confirm_dk"]:
        if name_ok(rec, st["name"]):
            st["verified"] = True
        else:
            st.update(name="food", denied=True)
    elif q == "portion" and ans["portion"] is not None:
        st["hint"] = ans["portion"]


def score(rec, st: dict, q: str) -> float:
    if q in st["asked"]:
        return 0.0
    if q == "portion":
        return Q_SCORE["portion"]
    if st["user_named"] or st["verified"]:
        return 0.0
    if q == "name":
        return Q_SCORE["name_reach"] * (1.0 if st["denied"] else rec["p_wrong"])
    return Q_SCORE["confirm_reach"] * rec["p_wrong"]


def play_uncertain(rec, ans: dict, budget: int) -> frozenset:
    st = new_state(rec)
    for _ in range(budget):
        sc = [score(rec, st, q) for q in QS]
        if max(sc) <= 0:
            break
        ask(rec, st, QS[int(np.argmax(sc))], ans)
    return frozenset(st["asked"])


def outcome(rec, asked: frozenset, ans: dict) -> dict:
    st = new_state(rec)
    for q in QS:                                      # outcome depends only on the SET asked (checked in the test)
        if q in asked:
            ask(rec, st, q, ans)
    m, k = price(rec, st["name"], rec["carved"], st["hint"])
    mv, _ = price(rec, st["name"], rec["V"], st["hint"])
    return dict(kcal=100 * abs(k / rec["kcal"] - 1), mass=100 * abs(m / rec["w"] - 1), dens=100 * abs(mv / rec["w"] - 1),
                code=code_hit(rec, st["name"]), name_ok=float(name_ok(rec, st["name"])), n=len(asked), name=st["name"])


SUBSETS = [frozenset(c) for n in range(4) for c in itertools.combinations(QS, n)]


def arm_outcomes(rec, seed: int, s: float) -> dict[str, dict]:
    """Every arm for one (object, seed, profile). H0 = empty set; H1 = {name}; H4 = {portion}; P-all = all three."""
    ans = answers(rec, seed, s)
    sub = {a: outcome(rec, a, ans) for a in SUBSETS}
    o_m, o_k = price(rec, rec["name_o"], rec["carved"])
    o_mv, _ = price(rec, rec["name_o"], rec["V"])
    out = {"H0": sub[frozenset()], "H1": sub[frozenset({"name"})], "H4": sub[frozenset({"portion"})], "P-all": sub[frozenset(QS)],
           "Q-confirm": sub[frozenset({"confirm"})], "Q-name": sub[frozenset({"name"})], "Q-portion": sub[frozenset({"portion"})],
           "ORACLE": dict(kcal=100 * abs(o_k / rec["kcal"] - 1), mass=100 * abs(o_m / rec["w"] - 1), dens=100 * abs(o_mv / rec["w"] - 1),
                          code=code_hit(rec, rec["name_o"]), name_ok=1.0, n=0, name=rec["name_o"])}
    rng = rng_for(rec["key"], 3, seed)
    perm = [QS[i] for i in rng.permutation(len(QS))]
    for b in (1, 2, 3):
        out[f"P-unc-B{b}"] = sub[play_uncertain(rec, ans, b)]
        out[f"P-rand-B{b}"] = sub[frozenset(perm[:b])]
        out[f"P-hind-B{b}"] = min((sub[a] for a in SUBSETS if len(a) <= b), key=lambda o: (o["kcal"], o["n"]))
    out["P-unc-first"] = dict(first=(lambda a: next(iter(a)) if a else None)(play_uncertain(rec, ans, 1)))
    out["P-hind-first"] = dict(first=next(iter(min((a for a in SUBSETS if len(a) == 1), key=lambda a: sub[a]["kcal"]))))
    return out


def run_all(recs: list[dict]) -> dict:
    """{profile: {arm: {metric: ndarray}, 'key': ndarray}} rows ordered key-major, seed-minor."""
    res = {}
    for prof, s in PROFILES.items():
        rows: dict[str, list] = {}
        keys = []
        for rec in recs:
            for seed in range(N_SEEDS):
                keys.append(rec["key"])
                for arm, o in arm_outcomes(rec, seed, s).items():
                    d = rows.setdefault(arm, {})
                    for k, v in o.items():
                        d.setdefault(k, []).append(np.nan if v is None else v)
        res[prof] = {a: {k: (np.array(v, object) if k in ("name", "first") else np.array(v, float)) for k, v in d.items()} for a, d in rows.items()}
        res[prof]["key"] = np.array(keys, object)
    return res


# ---------------------------------------------------------------- statistics (repo conventions: eval.synthstack_report.boot, eval.honest_metric.boot_median)
def med_ci(v, sc):
    ok = ~np.isnan(v)
    return boot_median(v[ok], sc[ok], N_BOOT, 0)


def diff(a, b, sc):
    ok = ~(np.isnan(a) | np.isnan(b))
    d, ci = boot(sc[ok], a[ok], b[ok], N_BOOT, 0)
    return d, ci[0], ci[1]


def h0_check(recs: list[dict]) -> dict:
    """H0 under MASS_BUDGET's conventions (stored predicted name, mass APE all rows, kcal = fndds_per100g with generic names excluded) for `recs`."""
    mass, kc = [], []
    for r in recs:
        m = mass_for(r["name_v"], r["carved"], r["fp"], r["hh"])["mass_g"]
        mass.append(100 * abs(m / r["w"] - 1))
        pg = kcal_pg(r["name_v"])
        if pg is not None and r["kcal"] > 0:
            kc.append(100 * abs(m * pg / r["kcal"] - 1))
    return dict(n=len(recs), mass=float(np.median(mass)), n_kcal=len(kc), kcal=float(np.median(kc)))


def split_keys(path: Path) -> list[str]:
    return [k for k in path.read_text().splitlines() if k]


# ---------------------------------------------------------------- report
ARMS = ["H0", "ORACLE", "H1", "H4", "P-all", "Q-confirm", "Q-name", "Q-portion"] + [f"P-{p}-B{b}" for p in ("unc", "rand", "hind") for b in (1, 2, 3)]
CIRC = {"H4", "P-all", "Q-portion"} | {f"P-{p}-B{b}" for p in ("unc", "rand", "hind") for b in (1, 2, 3)}   # portion hint may be applied: density/mass partly circular


def _f(t, d=1):
    return f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def table_arms(P, sc, mask, arms, title):
    out = [f"### {title}", "", "| arm | questions (mean) | kcal APE median [CI] | kcal diff vs H0 [CI] | mass APE median [CI] | mass diff vs H0 [CI] | density APE at oracle V median [CI] | FNDDS-code top-1 % | name matches % |",
           "|---|---|---|---|---|---|---|---|---|"]
    h0 = P["H0"]
    for a in arms:
        x = P[a]
        cell = lambda k: _f(med_ci(x[k][mask], sc[mask]))                                   # noqa: E731
        dif = lambda k: "-" if a == "H0" else _f(diff(x[k][mask], h0[k][mask], sc[mask]), 2)  # noqa: E731
        code = x["code"][mask]
        out.append(f"| {a} | {x['n'][mask].mean():.2f} | {cell('kcal')} | {dif('kcal')} | {cell('mass')} | {dif('mass')} | {cell('dens')}{' (circular)' if a in CIRC else ''} | "
                   f"{100 * np.nanmean(code):.1f} (n={int((~np.isnan(code)).sum() / N_SEEDS)}) | {100 * x['name_ok'][mask].mean():.1f} |")
    return out


def curve(P, sc, mask):
    rows = {"never": [med_ci(P["H0"]["kcal"][mask], sc[mask])] * 4}
    for pol in ("unc", "rand", "hind"):
        rows[pol] = [med_ci(P["H0"]["kcal"][mask], sc[mask])] + [med_ci(P[f"P-{pol}-B{b}"]["kcal"][mask], sc[mask]) for b in (1, 2, 3)]
    asked = {pol: [0.0] + [float(P[f"P-{pol}-B{b}"]["n"][mask].mean()) for b in (1, 2, 3)] for pol in ("unc", "rand", "hind")}
    return rows, asked


def plot_curve(rows, asked, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    lab = {"never": "never ask (H0)", "unc": "ask when uncertain", "rand": "random question", "hind": "hindsight oracle (upper bound)"}
    col = {"never": "#555555", "unc": "#1f77b4", "rand": "#d98c00", "hind": "#2a9d3c"}
    for pol, v in rows.items():
        x = np.arange(4) + {"never": 0, "unc": -0.04, "rand": 0.04, "hind": 0.08}[pol]
        m = np.array([t[0] for t in v]); lo = np.array([t[1] for t in v]); hi = np.array([t[2] for t in v])
        ax.errorbar(x, m, yerr=[m - lo, hi - m], marker="o", ms=4, capsize=2, color=col[pol], label=lab[pol])
    ax.set_xticks(range(4)); ax.set_xlabel("questions asked (budget; ask-when-uncertain may stop early)")
    ax.set_ylabel("median kcal APE %  (food-entry retrieval, 95 % CI)")
    ax.set_title("E1: MF3D held-out, 151 single items, MED simulated user"); ax.grid(alpha=0.3); ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=UH / "e1")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    held = set(split_keys(UH / "e1_heldout_keys.txt"))
    sens = set(split_keys(UH / "e1_sensitivity_keys_massbudget147.txt"))
    recs = load(held | sens)
    byk = {r["key"]: r for r in recs}
    res = run_all(recs)
    # long rows
    with open(a.out / "rows.csv", "w") as f:
        f.write("profile,arm,key,seed,kcal_ape,mass_ape,dens_ape,code_top1,name_ok,n_asked,name\n")
        for prof, P in res.items():
            for arm in ARMS:
                x = P[arm]
                for i, k in enumerate(P["key"]):
                    f.write(f'{prof},{arm},"{k}",{i % N_SEEDS},{x["kcal"][i]:.4f},{x["mass"][i]:.4f},{x["dens"][i]:.4f},{x["code"][i]},{x["name_ok"][i]},{int(x["n"][i])},"{x["name"][i]}"\n')
    md = []
    P = res["MED"]; sc = P["key"]
    m151 = np.array([k in held for k in sc]); m147 = np.array([k in sens for k in sc])
    n151 = len({k for k in sc[m151]})
    md += [f"Objects: {n151} (primary, category held-out), x {N_SEEDS} simulator seeds = {int(m151.sum())} rows per arm; clusters = objects.", ""]
    md += table_arms(P, sc, m151, ARMS, "Arm table, MED profile, primary split (151 objects)") + [""]
    # H0 conventions
    allr = load()
    md += ["### H0 under MASS_BUDGET conventions (reproduction)", "", "| set | n | mass median % | kcal median % (n) |", "|---|---|---|---|"]
    for nm, rs in (("all non-bowl", allr), ("147 mixed split", [r for r in allr if r["key"] in sens]), ("E1 151 split", [r for r in allr if r["key"] in held])):
        c = h0_check(rs)
        md.append(f"| {nm} | {c['n']} | {c['mass']:.1f} | {c['kcal']:.1f} ({c['n_kcal']}) |")
    md.append("")
    # curve
    rows, asked = curve(P, sc, m151)
    plot_curve(rows, asked, a.out / "curve_kcal_vs_questions.png")
    md += ["### Headline curve: median kcal APE % [95 % CI] vs questions asked (budget), 151 objects, MED", "", "| policy | 0 | 1 | 2 | 3 | mean questions actually asked at B = 1 / 2 / 3 |", "|---|---|---|---|---|---|"]
    for pol, lab in (("never", "never ask"), ("unc", "ask when uncertain"), ("rand", "random question"), ("hind", "hindsight oracle")):
        md.append(f"| {lab} | " + " | ".join(_f(t) for t in rows[pol]) + " | " + (" / ".join(f"{v:.2f}" for v in asked[pol][1:]) if pol != "never" else "-") + " |")
    md += ["", "Paired difference vs random at the same budget (unc minus rand, median kcal APE, points): " +
           "; ".join(f"B{b}: {_f(diff(P[f'P-unc-B{b}']['kcal'][m151], P[f'P-rand-B{b}']['kcal'][m151], sc[m151]), 2)}" for b in (1, 2, 3)), ""]
    # question-type value
    md += ["### Per-question-type value (kcal APE, single question, paired vs H0)", "", "| question | median [CI] | diff vs H0 [CI] | objects improved / worsened by > 5 pts |", "|---|---|---|---|"]
    h0k = P["H0"]["kcal"]
    for q in ("Q-confirm", "Q-name", "Q-portion"):
        d = P[q]["kcal"][m151] - h0k[m151]
        md.append(f"| {q[2:]} | {_f(med_ci(P[q]['kcal'][m151], sc[m151]))} | {_f(diff(P[q]['kcal'][m151], h0k[m151], sc[m151]), 2)} | {int((d < -5).sum())} / {int((d > 5).sum())} of {len(d)} rows |")
    from collections import Counter
    for lab, arm in (("first question chosen by ask-when-uncertain at B1", "P-unc-first"), ("single question chosen by the hindsight oracle at B1 (lowest kcal APE; ties go to the first listed)", "P-hind-first")):
        cnt = Counter(str(x) for x in P[arm]["first"][m151])
        md += ["", f"{lab}: " + ", ".join(f"{k} {100 * v / m151.sum():.0f} %" for k, v in cnt.most_common())]
    md.append("")
    # strata
    ok0 = P["H0"]["name_ok"]
    md += ["### Strata: is the VLM name (H0) correct? kcal APE median [CI] and diff vs H0, MED, 151 objects", "", "| stratum | n objects | arm | median [CI] | diff vs H0 [CI] |", "|---|---|---|---|---|"]
    for nm, m in (("H0 name correct", m151 & (ok0 == 1)), ("H0 name wrong", m151 & (ok0 == 0))):
        for arm in ("H0", "ORACLE", "H1", "P-unc-B1", "P-unc-B3", "P-rand-B1", "P-hind-B1"):
            md.append(f"| {nm} | {len(set(sc[m]))} | {arm} | {_f(med_ci(P[arm]['kcal'][m], sc[m]))} | {'-' if arm == 'H0' else _f(diff(P[arm]['kcal'][m], P['H0']['kcal'][m], sc[m]), 2)} |")
    md.append("")
    # profiles
    md += ["### Noise profile sensitivity: kcal diff vs H0 [CI] (151 objects)", "", "| arm | LOW | MED | HIGH |", "|---|---|---|---|"]
    for arm in ("H1", "H4", "P-all", "P-unc-B1", "P-unc-B2", "P-rand-B1", "P-hind-B1"):
        md.append(f"| {arm} | " + " | ".join(_f(diff(res[p][arm]["kcal"][m151], res[p]["H0"]["kcal"][m151], sc[m151]), 2) for p in ("LOW", "MED", "HIGH")) + " |")
    md.append("")
    # 147 sensitivity
    md += table_arms(P, sc, m147, ["H0", "ORACLE", "H1", "H4", "P-all", "P-unc-B1", "P-rand-B1", "P-hind-B1"], "Sensitivity: the 147-object mixed split (MASS_BUDGET held-out), MED") + [""]
    # failures
    def fail(arm, n=8):
        d = P[arm]["kcal"] - h0k
        per = {}
        for i, k in enumerate(sc):
            if m151[i]:
                per.setdefault(k, []).append(i)
        worst = sorted(per, key=lambda k: -np.mean([d[i] for i in per[k]]))[:n]
        out = [f"| {k} | {np.mean([h0k[i] for i in per[k]]):.0f} | {np.mean([P[arm]['kcal'][i] for i in per[k]]):.0f} | {byk[k]['name_v']} | "
               f"{Counter(P[arm]['name'][i] for i in per[k]).most_common(2)} |" for k in worst]
        return out
    for arm in ("H1", "P-unc-B3"):
        md += [f"### Failure cases: {arm}, the 8 objects whose kcal APE rises most vs H0 (mean over 5 seeds)", "", "| object | H0 kcal APE | arm kcal APE | VLM name | arm name(s) priced |", "|---|---|---|---|---|"] + fail(arm) + [""]
    for arm in ("H1", "P-unc-B3", "P-all", "Q-confirm", "Q-portion"):
        d = (P[arm]["kcal"] - h0k)[m151]
        md.append(f"- {arm}: worse by > 5 pts on {100 * np.mean(d > 5):.0f} % of rows, better by > 5 on {100 * np.mean(d < -5):.0f} %.")
    md.append("")
    (a.out / "tables.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
