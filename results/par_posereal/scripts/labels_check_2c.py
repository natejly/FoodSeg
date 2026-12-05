"""Stage 2c, step 5: compare the table "The four primary readings" of two summary.md files (label, remarks, flags and every other column).
    python -I labels_check_2c.py OLD.md NEW.md
Exit 0 when the label cell (**LITTLE**, ...) and the remarks cell of every arm are identical in both files, 1 otherwise.  The flags cell is printed old -> new (tiers 2 and 3 may add
NON-MONOTONE and FRAGILE); any other differing column is printed too (D_R2 is 'n/a' at Look 1 because tier 2 did not exist then)."""
import sys
from pathlib import Path


def table(path: str):
    lines = Path(path).read_text().splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith("## The four primary readings"))
    hdr, rows = None, {}
    for ln in lines[i + 1:]:
        if ln.startswith("## "):
            break
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if hdr is None:
            hdr = cells
        elif set("".join(cells)) <= set("-"):
            continue
        else:
            rows[cells[0]] = cells
    return hdr, rows


def main() -> int:
    old_h, old = table(sys.argv[1])
    new_h, new = table(sys.argv[2])
    bad = 0
    print("columns old:", old_h)
    print("columns new:", new_h)
    assert old_h == new_h, "the header of the table changed"
    assert list(old) == list(new), f"arms differ: {list(old)} vs {list(new)}"
    for arm in old:
        o, n = old[arm], new[arm]
        lab_same, rem_same = o[2] == n[2], o[3] == n[3]
        bad += (not lab_same) + (not rem_same)
        print(f"{arm}: label old {o[2]} new {n[2]} -> {'SAME' if lab_same else 'DIFFERENT'}; remarks {'SAME' if rem_same else 'DIFFERENT'}")
        if not rem_same:
            print(f"   remarks old: {o[3]}\n   remarks new: {n[3]}")
        print(f"   flags old: {o[4]}\n   flags new: {n[4]}")
        for j, (a, b) in enumerate(zip(o, n)):
            if j in (0, 1, 2, 3, 4) or a == b:
                continue
            print(f"   column '{old_h[j]}' old: {a}   new: {b}")
    print("RESULT:", "labels and remarks identical for all arms" if not bad else f"{bad} difference(s) in label or remarks")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
