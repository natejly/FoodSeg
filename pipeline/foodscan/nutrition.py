"""Food name -> density -> nutrients, via USDA FoodData Central (FNDDS) and a density table.

    from foodscan.nutrition import Nutrition
    n = Nutrition(api_key=os.environ["FDC_API_KEY"])     # DEMO_KEY works for testing (30 req/h)
    item = n.lookup("white rice cooked")
    est = n.estimate(item, volume_ml=180)
    est.mass_g, est.kcal, est.protein_g, est.carb_g, est.fat_g

Data sources
- FoodData Central search API, dataType "Survey (FNDDS)": foods as eaten, incl. cooked
  and mixed dishes; nutrients per 100 g. https://fdc.nal.usda.gov/api-guide/
- Density: a small hand-curated table in data/densities.csv (g/mL), seeded from
  FAO/INFOODS Density Database v2.0 and FNDDS "cup" portion weights. Add rows as your
  food set grows; every row should cite its source.
- Overrides: data/name_overrides.csv maps your free-text names to a fixed fdcId, so the
  VLM's wording never silently changes the lookup between runs.

All lookups are cached on disk (data/fdc_cache.json) to stay under the 1,000 req/h limit.
"""
from __future__ import annotations

import csv
import json
import math
import re
import statistics
import time
from dataclasses import dataclass, asdict
from functools import lru_cache
from pathlib import Path

import urllib.parse
import urllib.request

FDC_SEARCH = "https://api.nal.usda.gov/fdc/v1/foods/search"
NUTRIENT_IDS = {"kcal": 1008, "protein_g": 1003, "carb_g": 1005, "fat_g": 1004}
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"


@dataclass
class FoodItem:
    query: str
    fdc_id: int
    description: str
    data_type: str
    kcal_per_100g: float
    protein_per_100g: float
    carb_per_100g: float
    fat_per_100g: float
    density_g_per_ml: float | None
    density_source: str


@dataclass
class Estimate:
    name: str
    volume_ml: float
    density_g_per_ml: float
    mass_g: float
    kcal: float
    protein_g: float
    carb_g: float
    fat_g: float
    fdc_id: int
    fdc_description: str


class Nutrition:
    def __init__(self, api_key: str = "DEMO_KEY", data_dir: Path | str = DEFAULT_DATA_DIR,
                 data_type: str = "Survey (FNDDS)", density_lookup=None,
                 density_min_conf: float = 0.5):
        # density_lookup: optional callable name -> (g/mL, source, confidence), e.g.
        # foodscan.density_table.lookup (bulk densities for envelope volumes). Tried first;
        # accepted when confidence >= density_min_conf, else the densities.csv logic below.
        self.density_lookup = density_lookup
        self.density_min_conf = density_min_conf
        self.api_key = api_key
        self.data_dir = Path(data_dir)
        self.data_type = data_type
        self.cache_path = self.data_dir / "fdc_cache.json"
        self.cache: dict[str, dict] = {}
        if self.cache_path.exists():
            self.cache = json.loads(self.cache_path.read_text())
        self.densities = self._load_csv(self.data_dir / "densities.csv")
        self.overrides = self._load_csv(self.data_dir / "name_overrides.csv")

    # ---- public -----------------------------------------------------------

    def lookup(self, name: str) -> FoodItem:
        key = _norm(name)
        ov = self.overrides.get(key)
        if ov and ov.get("fdc_id"):
            hit = self._fdc_search(ov.get("fdc_query") or name, fdc_id=int(ov["fdc_id"]))
        else:
            hit = self._fdc_search(name)
        dens, src = self.density_for(name, hit["description"])
        nut = hit["nutrients"]
        return FoodItem(
            query=name, fdc_id=hit["fdcId"], description=hit["description"],
            data_type=hit["dataType"],
            kcal_per_100g=nut.get("kcal", 0.0), protein_per_100g=nut.get("protein_g", 0.0),
            carb_per_100g=nut.get("carb_g", 0.0), fat_per_100g=nut.get("fat_g", 0.0),
            density_g_per_ml=dens, density_source=src,
        )

    def estimate(self, item: FoodItem, volume_ml: float, density_override: float | None = None) -> Estimate:
        dens = density_override or item.density_g_per_ml
        if dens is None:
            raise ValueError(f"no density for '{item.query}' ({item.description}); add it to densities.csv")
        mass = volume_ml * dens
        f = mass / 100.0
        return Estimate(
            name=item.query, volume_ml=volume_ml, density_g_per_ml=dens, mass_g=mass,
            kcal=item.kcal_per_100g * f, protein_g=item.protein_per_100g * f,
            carb_g=item.carb_per_100g * f, fat_g=item.fat_per_100g * f,
            fdc_id=item.fdc_id, fdc_description=item.description,
        )

    def estimate_from_mass(self, item: FoodItem, mass_g: float, volume_ml: float = 0.0) -> Estimate:
        """Nutrients for a mass already derived by the mass step (envelope x bulk density etc.);
        `item` comes from lookup() with the same name the mass step used."""
        f = mass_g / 100.0
        return Estimate(
            name=item.query, volume_ml=volume_ml, density_g_per_ml=(mass_g / volume_ml if volume_ml else 0.0),
            mass_g=mass_g, kcal=item.kcal_per_100g * f, protein_g=item.protein_per_100g * f,
            carb_g=item.carb_per_100g * f, fat_g=item.fat_per_100g * f,
            fdc_id=item.fdc_id, fdc_description=item.description)

    def density_for(self, name: str, fdc_description: str = "") -> tuple[float | None, str]:
        """Best density row: exact override name, then longest keyword match."""
        if self.density_lookup is not None:
            d, src, conf = self.density_lookup(name)
            if conf >= self.density_min_conf:
                return d, src
        key = _norm(name)
        row = self.densities.get(key)
        if row:
            return float(row["density_g_per_ml"]), row.get("source", "densities.csv")
        best, best_len = None, 0
        hay = f"{key} {_norm(fdc_description)}"
        for k, r in self.densities.items():
            if k in hay and len(k) > best_len:
                best, best_len = r, len(k)
        if best:
            return float(best["density_g_per_ml"]), best.get("source", "densities.csv") + " (keyword)"
        return None, "missing"

    # ---- FDC --------------------------------------------------------------

    def _fdc_search(self, query: str, fdc_id: int | None = None) -> dict:
        ck = f"{self.data_type}|{query}|{fdc_id or ''}"
        if ck in self.cache:
            return self.cache[ck]
        # POST with a JSON body: the GET form's URL-encoded "Survey (FNDDS)" was
        # rejected intermittently by the API's front end.
        url = FDC_SEARCH + "?" + urllib.parse.urlencode({"api_key": self.api_key})
        body = json.dumps({"query": query, "dataType": [self.data_type], "pageSize": 10}).encode()
        for attempt in range(3):
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = json.loads(r.read())
                break
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    raise RuntimeError(
                        "FDC rate limit hit (DEMO_KEY: 30/h; real key: 1,000/h). "
                        "Get a free key at https://fdc.nal.usda.gov/api-key-signup") from e
                if attempt == 2:
                    raise RuntimeError(f"FDC request failed for '{query}': HTTP {e.code}") from e
                time.sleep(2 * (attempt + 1))
            except Exception as e:  # noqa: BLE001
                if attempt == 2:
                    raise RuntimeError(f"FDC request failed for '{query}': {e}") from e
                time.sleep(2 * (attempt + 1))
        foods = data.get("foods", [])
        if not foods:
            raise LookupError(f"FDC: nothing found for '{query}' in {self.data_type}")
        if fdc_id is not None:
            chosen = next((f for f in foods if f["fdcId"] == fdc_id), None)
            if chosen is None:
                raise LookupError(f"FDC: override fdcId {fdc_id} not in results for '{query}'")
        else:
            chosen = _rank(query, foods)[0]
        hit = {
            "fdcId": chosen["fdcId"], "description": chosen["description"],
            "dataType": chosen.get("dataType", ""),
            "nutrients": _extract_nutrients(chosen.get("foodNutrients", [])),
            "alternatives": [(f["fdcId"], f["description"]) for f in foods[:5]],
        }
        self.cache[ck] = hit
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps(self.cache, indent=1))
        return hit

    # ---- files ------------------------------------------------------------

    @staticmethod
    def _load_csv(path: Path) -> dict[str, dict]:
        if not path.exists():
            return {}
        with open(path, newline="") as f:
            return {_norm(r["name"]): r for r in csv.DictReader(f) if r.get("name")}


_PENALTY_WORDS = ("with sauce", "with gravy", "as ingredient", "baby food", "fast food",
                  "restaurant", "frozen", "canned", "from fast food", "ns as to")


def _rank(query: str, foods: list[dict]) -> list[dict]:
    """Prefer the plainest description that covers the query words.

    FDC's own ranking often puts compound dishes first ("Chicken breast, grilled
    with sauce, skin eaten" for "grilled chicken breast"). Score = query-word
    coverage minus a penalty per comma-separated qualifier and per flagged phrase.
    """
    qwords = set(_norm(query).split())

    def score(f: dict) -> float:
        d = _norm(f["description"])
        dwords = set(d.replace(",", " ").split())
        coverage = len(qwords & dwords) / max(len(qwords), 1)
        extra = len(dwords - qwords)              # words the user didn't ask for
        qualifiers = d.count(",")
        penalty = sum(1 for w in _PENALTY_WORDS if w in d)
        return coverage * 10 - 0.5 * qualifiers - 0.3 * extra - 2 * penalty

    return sorted(foods, key=score, reverse=True)


def _extract_nutrients(food_nutrients: list[dict]) -> dict[str, float]:
    out = {}
    for fn in food_nutrients:
        nid = fn.get("nutrientId") or fn.get("nutrient", {}).get("id")
        val = fn.get("value", fn.get("amount"))
        for k, want in NUTRIENT_IDS.items():
            if nid == want and val is not None:
                out[k] = float(val)
    return out


def _norm(s: str) -> str:
    return " ".join(s.lower().replace(",", " ").split())


def to_dict(x) -> dict:
    return asdict(x)


# ---- offline FNDDS (data/fndds/fndds_2019_2020_per100g.csv, see data/fndds/sources.md) ----------

# spelling / wording variants the VLM and datasets use -> FNDDS wording
_FNDDS_ALIASES = {"doughnut": "donut", "burger": "hamburger", "hashbrown": "hash brown", "yoghurt": "yogurt",
                  "sandwiche": "sandwich", "quesedilla": "quesadilla", "mac": "macaroni", "frankfurter": "hot dog",
                  "fry": "french fries", "chip": "chips", "meatloaf": "meat loaf",
                  "tofu": "soybean curd", "omelette": "omelet"}


def _matching():
    from . import matching
    return matching


def _sing(w: str) -> str:
    from .density_table import _sing as sing
    w = sing(w)
    return w[:-2] + "y" if len(w) > 4 and w.endswith("ie") else w    # brownie / brownies / browny -> browny


_SHAPE_WORDS = {"slice", "stick", "piece", "chunk", "strip", "wedge", "cube", "segment", "serving", "portion", "grill", "grilled"}


def _toks(s: str, alias: bool = False) -> list[str]:
    out = []
    for w in re.sub(r"\([^)]*\)", " ", s.lower().replace("_", " ").replace(",", " , ")).replace("-", " ").split():
        w = re.sub(r"[^a-z0-9,]", "", w)
        if w:
            if w == ",":
                out.append(",")
            elif alias:
                if _matching().at_least("L1"):
                    a = {**_FNDDS_ALIASES, "doughnut": "doughnut", **_matching().ALIAS_L1}.get(_sing(w), _sing(w)).split()
                else:
                    a = _FNDDS_ALIASES.get(_sing(w), _sing(w)).split()
                out += [_sing(x) for x in a] if _matching().at_least("L1") else a    # L1: "fries" must be the indexed "fry"
            else:
                out += _sing(w).split()
    return out


@lru_cache(maxsize=4)
def _fndds_index(path: str) -> list[dict]:
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            t = _toks(r["description"])
            i = t.index(",") if "," in t else len(t)
            rows.append({"code": r["food_code"], "desc": r["description"], "head": [w for w in t[:i]],
                         "rest": {w for w in t[i:] if w != ","}, "nutr": {k: float(r[k]) for k in ("kcal", "protein_g", "carb_g", "fat_g")}})
    return rows


def _fndds_score(q: list[str], r: dict) -> float:
    qs, hs = set(q), set(r["head"])
    allw = hs | r["rest"]
    if not qs or not q[-1] in allw:                      # the query's head noun must appear
        return -1e9
    cover = len(qs & allw) / len(qs)
    s = 10 * cover
    if set(r["head"]) == qs:                              # "Apple, raw" for "apple"
        s += 6
    elif q[-1] in hs:
        s += 3
    else:
        s -= 1.5                                          # head noun only in a qualifier ("... as ingredient in omelet")
    s -= 1.5 * len(hs - qs) + 0.4 * len(r["rest"] - qs)   # words the query did not ask for
    if hs & {"sandwich", "salad", "soup", "milk", "sauce", "pie", "cake", "bar"} - qs:
        s -= 3                                            # a different dish that merely contains the word
    if r["rest"] & {"nfs", "ns"}:
        s += 1.5                                          # not-further-specified = the generic average
    elif r["rest"] & {"raw", "cooked", "plain"}:
        s += 0.8
    if r["rest"] & {"baby", "infant", "dietetic", "diet", "low", "fat", "restaurant", "frozen", "canned", "dry", "dried", "mix", "powder"} - qs:
        s -= 2
    return s


def fndds_per100g(name: str, data_dir: Path | str = DEFAULT_DATA_DIR) -> dict | None:
    r = _fndds_per100g(name, str(data_dir))
    return dict(r) if r else None


@lru_cache(maxsize=4096)
def _fndds_per100g(name: str, data_dir: str) -> dict | None:
    """Offline FNDDS 2019-2020 per-100 g lookup by free-text name (no network). Ranks every FNDDS description
    by word coverage of the query, head-noun agreement and plainness (see _fndds_score). Returns
    kcal/protein_g/carb_g/fat_g/source/matched/food_code, or None when no description contains the head noun."""
    path = Path(data_dir) / "fndds" / "fndds_2019_2020_per100g.csv"
    if not path.exists():
        return None
    top = fndds_ranked(name, 1, data_dir)
    if not top:
        return None
    best = top[0]
    return {**best["nutr"], "source": f"offline FNDDS 2019-2020 {best['code']} - {best['desc']}",
            "matched": best["desc"], "food_code": best["code"]}


@lru_cache(maxsize=2)
def _idf(path: str) -> dict:
    """idf of every description token over the FNDDS table (log((N+1)/(df+1)) / 4: a median word ~1, boilerplate like 'ns', 'as', 'to' ~0.1)."""
    idx = _fndds_index(path)
    df: dict[str, int] = {}
    for r in idx:
        for w in set(r["head"]) | r["rest"]:
            df[w] = df.get(w, 0) + 1
    return {w: math.log((len(idx) + 1) / (c + 1)) / 4 for w, c in df.items()}


def _fndds_score_idf(q: list[str], r: dict, idf: dict, qstate: set, default_cooked: bool) -> float:
    """L2/L3 scorer: _fndds_score with idf-weighted coverage and extra-word penalties; L3 adds raw/cooked agreement.
    Weights are matching.P (picked on TUNE, results/food_matching/RESULTS.md)."""
    P = _matching().P
    qs, hs = set(q), set(r["head"])
    allw = hs | r["rest"]
    if not qs or q[-1] not in allw:
        return -1e9
    w = lambda t: idf.get(t, 2.0)                                        # noqa: E731
    cover = sum(w(t) for t in qs & allw) / max(sum(w(t) for t in qs), 1e-9)
    s = 10 * cover
    if hs == qs:
        s += 6
    elif q[-1] in hs:
        s += P["head_in"]
    else:
        s -= P["head_out"]
    s -= P["x_head"] * sum(w(t) for t in hs - qs) + P["x_rest"] * sum(w(t) for t in r["rest"] - qs)
    if hs & {"sandwich", "salad", "soup", "milk", "sauce", "pie", "cake", "bar", "toast", "squash"} - qs:
        s -= 3
    if r["rest"] & {"nfs", "ns"}:
        s += P["nfs"]
    elif r["rest"] & {"raw", "cooked", "plain"}:
        s += 0.8
    if r["rest"] & {"baby", "infant", "dietetic", "diet", "low", "fat", "restaurant", "frozen", "canned", "dry", "dried", "mix", "powder", "stuffed", "flavored"} - qs:
        s -= 2
    if _matching().at_least("L3"):
        ds = _matching().state_of(allw)
        if qstate:                                                        # asked for a state: agree with it, cooked words are interchangeable
            s += 2.0 if qstate & ds else (-1.5 if ds and not (ds & _matching().COOKED_WORDS and qstate & _matching().COOKED_WORDS) else 0)
        elif default_cooked:
            s += -P["raw"] if "raw" in ds else (P["cooked"] if ds & _matching().COOKED_WORDS else 0)
    return s


def fndds_ranked(name: str, k: int = 5, data_dir: Path | str = DEFAULT_DATA_DIR) -> list[dict]:
    """Top-k FNDDS index rows (dicts with code, desc, nutr) of the lexical matcher, best first; [] when none contains the head noun."""
    path = Path(data_dir) / "fndds" / "fndds_2019_2020_per100g.csv"
    if not path.exists():
        return []
    m = _matching()
    if m.at_least("L1"):
        name = m.strip_parts(name)
    if m.l1b():
        name = m.phrase_alias(name)
    q = _toks(name, alias=True)
    qstate = m.state_of(q) if m.at_least("L3") else set()
    core = [w for w in q if w not in _SHAPE_WORDS and not (qstate and w in m.STATE)]       # "tomato slice" -> "tomato"
    q = core or q
    idx = _fndds_index(str(path))
    idf = _idf(str(path)) if m.at_least("L2") else None
    dc = m.at_least("L3") and not qstate and bool(set(q) & m.COOKED_DEFAULT)
    b = m.l1b()
    if b:
        qset, single = set(q), m.single_ingredient(name, q, _SHAPE_WORDS)
    for kk in range(len(q), 0, -1):                      # head noun = last word; else drop trailing words
        if b and q[kk - 1] in m.FUNCTION_WORDS:          # R3: "on" in "corn on the cob" is not a head noun
            continue
        if idf is None:
            scored = [(_fndds_score(q[:kk], r), i) for i, r in enumerate(idx)]
        else:
            scored = [(_fndds_score_idf(q[:kk], r, idf, qstate, dc), i) for i, r in enumerate(idx)]
        scored.sort(key=lambda x: (-x[0], x[1]))
        if b:                                            # R1 / R2 as a filter; no eligible candidate -> keep the unfiltered ranking
            ok = [(sc, i) for sc, i in scored if sc > -1e8 and not m.ineligible(set(idx[i]["head"]) | idx[i]["rest"], qset, single)]
            if ok:
                scored = ok
        if scored and scored[0][0] > -1e8:
            return [idx[i] for sc, i in scored[:k] if sc > -1e8]
    return []


def fndds_by_code(code: int | str, data_dir: Path | str = DEFAULT_DATA_DIR) -> dict | None:
    path = Path(data_dir) / "fndds" / "fndds_2019_2020_per100g.csv"
    for r in _fndds_index(str(path)):
        if r["code"] == str(int(code)):
            return {**r["nutr"], "matched": r["desc"], "food_code": r["code"]}
    return None


def composite_per100g(name: str, data_dir: Path | str = DEFAULT_DATA_DIR) -> dict | None:
    """L4 fallback for "A with B" / "A and B" names that no single FNDDS entry explains: component per-100 g values weighted
    0.6 / 0.4 (two parts) or equally. None when the name is not a composite or the full-name entry already covers every word."""
    m = _matching()
    parts = m.components(name)
    if len(parts) < 2:
        return None
    full = fndds_ranked(name, 1, data_dir)
    q = {w for w in _toks(name, alias=True) if w not in _SHAPE_WORDS and w not in ("with", "and", "in", "on", "over", "topped")}
    if full and q <= set(full[0]["head"]) | full[0]["rest"]:
        return None
    sub = [fndds_per100g(p, data_dir) for p in parts]
    if not all(sub):
        return None
    wts = [0.6, 0.4] if len(sub) == 2 else [1 / len(sub)] * len(sub)
    out = {k: sum(w * x[k] for w, x in zip(wts, sub)) for k in ("kcal", "protein_g", "carb_g", "fat_g")}
    return {**out, "source": "composite of " + " + ".join(x["matched"] for x in sub), "matched": name, "food_code": None}


def local_per100g(name: str, data_dir: Path | str = DEFAULT_DATA_DIR) -> dict | None:
    """Offline per-100 g lookup: data/nutrition_local.csv (exact name, else longest table name contained in
    `name`, word-bounded), then the bundled FNDDS table (fndds_per100g). Returns
    kcal/protein_g/carb_g/fat_g/source/matched, or None."""
    rows = Nutrition._load_csv(Path(data_dir) / "nutrition_local.csv")
    key = _norm(name)
    r = rows.get(key)
    if r is None:
        hits = [k for k in rows if f" {k} " in f" {key} "]
        r = rows[max(hits, key=len)] if hits else None
    if r is None:
        return (_matching().at_least("L4") and composite_per100g(name, data_dir)) or fndds_per100g(name, data_dir)
    return {**{k: float(r[k]) for k in ("kcal", "protein_g", "carb_g", "fat_g")},
            "source": "local:nutrition_local.csv - " + r["source"], "matched": r["name"]}


@lru_cache(maxsize=2)
def generic_per100g(data_dir: Path | str = DEFAULT_DATA_DIR) -> dict | None:
    """Flagged fallback for an unnamed ("food") item: per-nutrient median of the FNDDS values of every food in the
    bulk-density table (the foods the pipeline knows densities for). Low confidence by construction."""
    from .density_table import default_table
    rows = [r for r in (fndds_per100g(t.food, data_dir) for t in default_table().base_rows) if r]
    if not rows:
        return None
    med = {k: statistics.median(r[k] for r in rows) for k in ("kcal", "protein_g", "carb_g", "fat_g")}
    return {**med, "source": "generic_fallback", "matched": f"median of {len(rows)} common foods (FNDDS)"}


if __name__ == "__main__":
    k = local_per100g("kiwi")
    assert k and k["kcal"] == 61 and k["matched"] == "kiwi"
    assert local_per100g("Sweet Potato")["matched"] == "sweet potato"
    assert local_per100g("sliced kiwi fruit")["matched"] == "kiwi"
    assert local_per100g("unobtainium zzyzx") is None
    g = generic_per100g()
    assert g and 20 < g["kcal"] < 400 and g["source"] == "generic_fallback", g
    assert fndds_by_code(11000000)["kcal"] == 70.0                      # Milk, human
    assert fndds_per100g("apple")["matched"].startswith("Apple"), fndds_per100g("apple")
    print("nutrition local self-check ok")
