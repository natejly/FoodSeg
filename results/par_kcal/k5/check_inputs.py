"""K5 step 1: sha256 and header check of the two exported input files (stdlib only; reads only the first line and the byte count of each file)."""
import hashlib
import json
import sys

WT = "/home/nate/Thesis/.claude/worktrees/par-tracks"
K5 = "/home/nate/data/foodseg_par/kcal/k5"

fz = json.load(open(WT + "/results/par_kcal/frozen/FREEZE.json"))
print("FREEZE.json top-level keys:", sorted(fz.keys()))


def find_header(obj, path=""):
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = path + "/" + k
            if "header" in k.lower():
                out.append((p, v))
            out.extend(find_header(v, p))
    return out


hdrs = find_header(fz)
for p, v in hdrs:
    print("header key:", p, "->", (v if isinstance(v, str) else repr(v))[:400])

frozen_header = None
for p, v in hdrs:
    if isinstance(v, str) and "," in v:
        frozen_header = v
        break
if frozen_header is None:
    print("NO FROZEN HEADER STRING FOUND")
    sys.exit(3)

ok_all = True
for name in ("test_arm_volumes.csv", "dev_arm_volumes.csv"):
    path = K5 + "/" + name
    raw = open(path, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    first = raw.split(b"\n", 1)[0].decode("utf-8").rstrip("\r")
    nlines = raw.count(b"\n")
    same = first == frozen_header
    ok_all = ok_all and same
    print(f"{name}: sha256 {sha}  bytes {len(raw)}  newline_count {nlines}  header_equals_frozen {same}")
    if not same:
        print("  file header:  ", first[:500])
        print("  frozen header:", frozen_header[:500])
print("ALL HEADERS EQUAL" if ok_all else "HEADER MISMATCH")
sys.exit(0 if ok_all else 4)
