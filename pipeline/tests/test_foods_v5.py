"""v5 procedural generators: disjoint from the original pools, importable without side effects, enable() yields valid meals."""
import subprocess
import sys
from pathlib import Path

CODE = """
import numpy as np
from synth import spec_hard as S, meals, looks, density
old = {f[0] for f in S.FILLS} | {t[0] for t in S.TOPPINGS} | {g[0] for g in S.GREENS}
old_t = {t["name"] for t in meals.TEMPLATES}
from synth import foods_v5 as F
assert {f[0] for f in S.FILLS} | {t[0] for t in S.TOPPINGS} | {g[0] for g in S.GREENS} == old    # import changes nothing
new = {f[0] for f in F.FILLS + F.TOPPINGS + F.GREENS}
assert not (new & old) and not ({t["name"] for t in F.TEMPLATES} & old_t)
F.enable()
assert {f[0] for f in S.FILLS} | {t[0] for t in S.TOPPINGS} | {g[0] for g in S.GREENS} == new
rng = np.random.default_rng(0)
for n in new:
    looks.look(n, rng); looks.physics(n); looks.optics(n); assert density.density_for(n) > 0
for _ in range(40):
    m = meals.sample_meal(rng, None)
    assert m["source"] in ("template", "random")
    assert all(h in new for h in (m["heap"] or [])) and all(t in new for t in (m["toppings"] or []))
print("ok")
"""


def test_foods_v5():
    r = subprocess.run([sys.executable, "-c", CODE], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
    assert r.returncode == 0 and "ok" in r.stdout, r.stderr[-800:]
