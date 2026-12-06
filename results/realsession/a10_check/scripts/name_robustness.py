"""MAIN/realsession A10 check: does the tool's pricing raise on any name string that a sheet or the chain's namer could hold?  (a crash on one name would end a session-day run)

usage (PYTHONPATH = PAR's clean copy and its pipeline folder): python name_robustness.py OUT.txt
Calls par_kcal_session.price_one (the function every priced row goes through) inside the tool's own guard context for ~60 odd names, with the F1 function loaded the way run_common loads it.
"""
import sys
from eval import par_kcal_session as PK

names = ["kiwi", "Kiwi fruit", "KIWI", "kiwis", "sweet potato", "sweet potatoes", "Sweet-Potato", "sweet_potato", "french fries", "donut", "pad thai", "chicken wings, fried", "apple (red)",
         "salade à la carte", "日本語", "a", "a" * 500, "123", "n/a", "None", "nan", "mango/papaya", "mac & cheese", "o'brien potatoes", "#1", '"quoted"', "line\nbreak", "tab\tname",
         ";semicolon", "ice-cream", "ice_cream", "pizza slice", "toast", "orange", "banana", "cookie", "bread", "rice", "pasta", "broccoli", "carrot", "egg", "cheese", "salmon", "steak", "tofu",
         "mixed vegetables", "fruit salad", "unknown", "object", "food", "plate", "bowl of soup", "☃", "café latte", "  padded  ", "UPPER CASE NAME", "ground beef (80/20)", "100% juice"]
L, bad = [], []
with PK.test_names_priceable(True) as g:
    fns = [PK.load_f1(g["freeze"])]
    for n in names:
        try:
            p = PK.price_one(n, 100.0, fns, None)
            row = fns[0].table["rows"].get(PK.P.norm_name(n))
            L.append(f"ok    {n[:40]!r:44} S {p['f']['S']['mass_g']:8.2f} g  F1 {p['f']['F1']['mass_g']:8.2f} g ({'row' if row else 'S'})  kcal/100g {p['kcal100_e0']}  table {p['nutrition_table']}")
        except Exception as e:                                                                       # noqa: BLE001
            bad.append(n)
            L.append(f"RAISED {n[:40]!r}: {type(e).__name__}: {str(e)[:150]}")
L.append(f"RESULT: {len(names) - len(bad)} of {len(names)} names priced without an exception" + ("" if not bad else f"; raised on {len(bad)}: {[b[:30] for b in bad]}"))
open(sys.argv[1], "w").write("\n".join(L) + "\n")
print("\n".join(L[-1:]))
