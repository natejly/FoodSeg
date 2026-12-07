#!/usr/bin/env python3
"""CONFIRM-2 results generator: writes docs/CONFIRM2_RESULTS.md from the published files of the one sealed run (pre-registration 8.2 item 7).

    python3 pipeline/tools/c2_results_doc.py write --arms summary_arms.json --compare report.json --prereg TEXT.md --prereg-sha256 HEX --out docs/CONFIRM2_RESULTS.md
    python3 pipeline/tools/c2_results_doc.py check --doc docs/CONFIRM2_RESULTS.md (the same input arguments)

The fixed parts of the document are templates in this file.  Every sentence of the pre-registration that the document quotes is READ from the text file at generation
time (its sha256 is checked first, so a sentence cannot drift).  A template never holds a number or a label of its own: it prints what the inputs hold, and every label is
printed in bold after the id of its hypothesis so that `check` can find it.

`write` refuses: an output file that exists; a text file whose sha256 is not the one given; inputs that contradict themselves (a label that its own interval does not give
under section 7.1, a Holm value, a flag, a ship decision, a stage-1 status that the rules of 3.7 and 7.4 do not give); a corrected table without the declaration of the bug;
a pooled sentence ("N of 12 were supported"); a sentence that claims or suggests that the result holds for other foods (outside the quoted sentences of the pre-registration);
a configuration named as the final system that is not the row of the ship table that applies; a label printed outside the grammar of the document.
`check` runs the same audits on an existing document and regenerates it from the inputs (REGEN): it exits 1 with one line per finding.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path


class Refused(Exception):
    """The generator refuses; nothing is written."""


# ------------------------------------------------------------------------------------------------------------------------------ vocabulary
LABELS = ("LABELS DIFFER, ESTIMATES CONSISTENT", "SAME LABEL, ESTIMATES DIFFER", "NOT REPLICATED", "NOT SUPPORTED", "NOT SHOWN-F", "SUPPORTED-F", "INCONCLUSIVE",
          "NOT TESTED", "NOT SHOWN", "DIFFERENT LABEL", "SAME LABEL", "REPLICATED", "SUPPORTED", "REVERSED")
_LAB = "|".join(re.escape(x) for x in sorted(LABELS, key=len, reverse=True))
BOLD_RE = re.compile(r"\*\*(" + _LAB + r")\*\*")
BARE_RE = re.compile(r"(?<![\w*-])(" + _LAB + r")(?![\w*])")
FAM_RE = re.compile(r"families as units: (?:\[(-?\d+\.\d+), (-?\d+\.\d+)\]|not computed), H1-F: \*\*(SUPPORTED-F|NOT SHOWN-F|NOT TESTED)\*\*")
PAIR_RE = re.compile(r"\b(H1-F|H1|HA[1-5]|R[1-6])(?: is|:) \*\*(" + _LAB + r")\*\*")
NUM_RE = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")
SECTION_RE = re.compile(r"sections?\s+\d+(?:\.\d+)?[a-z]?(?:(?:,\s*|\s+(?:and|to)\s+)\d+(?:\.\d+)?[a-z]?)*")
ZERO_RE = re.compile(r"\b(?:below|above|about|includes|excludes|exclude) 0\b|\bU(?:_F)? < 0\b")
SMALL = 1.0                       # 7.1: a SUPPORTED change smaller than this carries the sentence
NOT_SUPPORTED_MARGIN = -2.0       # 7.1
MIN_CHANGED, MIN_SCENES = 20, 8   # 4.1, HA3
ALPHA = 0.05

READS = {"H1": ("main",), "H1-F": ("main",), "HA1": ("main",), "HA2": ("main",), "HA3": ("main",), "HA4": ("main",), "HA5": ("main", "rep2", "rep3")}
CONTRAST_OF = {"H1": "D1", "HA1": "D2", "HA2": "D3", "HA3": "D4", "HA4": "D5", "HA5": "D6", "R6": "D9"}
FLAG_READS = {1: ("main",), 2: ("v3b_nom",), 3: ("main",), 4: ("main",), 5: ("main",)}
REPCOLS = ("first test label", "label comparison", "word")
ARM_NAME = {"T2_C1": "T2(C1)", "C1": "C1", "C2": "C2", "R0": "R0 (FROZEN-1)"}
RANK = {"FROZEN-1": 0, "chain with C1": 1, "chain with C2": 1, "FROZEN-2": 2}
SHIPS = ("FROZEN-2", "chain with C1", "chain with C2", "FROZEN-1", "not decided")
STATUS_WORDS = {"PASSED": "passed", "FALLBACK": "proceeds with the fallback", "NOT TESTED": "arithmetic arms not tested"}

POOLED = [r"\b\d+\s+(?:of|out of)\s+(?:the\s+)?(?:12|twelve)\b", r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|all|none|most|many|some)\s+(?:of|out of)\s+(?:the\s+)?(?:12|twelve)\b",
          r"\b(?:12|twelve)\s+(?:hypotheses|labels|tests)\b[^.\n]*\b(?:supported|replicated|confirmed|held)\b", r"\b\d+\s+(?:hypotheses|labels|rows|tests|contrasts)\s+(?:were|are|was)\s+(?:supported|replicated|confirmed|not shown|reversed)\b",
          r"\bhypotheses\s+(?:were|was)\s+(?:all\s+)?(?:supported|replicated)\b", r"\b(?:supported|replicated|confirmed)\s*:\s*\d+\s*(?:/|of)\s*\d+\b", r"\b\d+\s*/\s*12\b"]
OTHER_FOODS = [r"\bother foods?\b", r"\bnew foods?\b", r"\bunseen foods?\b", r"\bany foods?\b", r"\ball foods?\b", r"\bfoods? outside\b", r"\bgenerali[sz]", r"\bholds? for\b", r"\bcarr(?:y|ies) over\b",
               r"\bin general\b", r"\bother (?:plates|meals|meshes|families|diets|cuisines)\b", r"\breal (?:meals?|food|plates?)\b", r"\bnew families\b", r"\bwill (?:work|help|hold)\b", r"\bdeploy"]
CONFIG_RE = re.compile(r"FROZEN-[12]|T2\(C[12]\)|T2\(R0\)|chain with C[12]|\bC[12]\b|\bCV\b|\bR0\b|\bBASE\b|density line|price table|path [KE]\b")
SHIP_WORD_RE = re.compile(r"\b(?:ships|shipped|final system)\b")
NEGATED_SHIP_RE = re.compile(r"\b(?:does not ship|do not ship|not ship|is not shipped|not named as|no component ships|nothing ships|cannot ship)\b")


# ------------------------------------------------------------------------------------------------------------------------------ small helpers
def fin(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _fx(x, nd: int) -> str:
    s = f"{float(x):.{nd}f}"
    return s[1:] if s.startswith("-") and float(s) == 0 else s


def f2(x) -> str:
    return _fx(x, 2)


def f3(x) -> str:
    return _fx(x, 3)


def f4(x) -> str:
    return _fx(x, 4)


def ival(r: dict) -> str:
    return f"{f2(r['point'])} [{f2(r['lo'])}, {f2(r['hi'])}]"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def base_label(lab: str) -> str:
    return str(lab).split(" below")[0].strip()


def lower_labels(s: str) -> str:
    """Free text of an input is printed with its label words in lower case: a label is printed only where the grammar of the document puts it."""
    return re.sub(_LAB, lambda m: m.group(0).lower(), str(s))


def pos0(lo, hi) -> str:
    return "lies wholly below 0" if hi < 0 else ("lies wholly above 0" if lo > 0 else "includes 0")


def hits(patterns, text: str) -> list:
    out = []
    for p in patterns:
        m = re.search(p, text, re.I)
        if m:
            out.append(m.group(0))
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the pre-registration text
class Spec:
    """The sentences of the pre-registration that the document quotes, read from the text file (sha256 checked, each anchor matched exactly once)."""

    def __init__(self, path, sha256: str):
        raw = Path(path).read_bytes()
        got = sha256_bytes(raw)
        if got != str(sha256).lower():
            raise Refused(f"the pre-registration text {Path(path).name} has sha256 {got}, not the {sha256} that was given")
        self.name, self.sha, self.text = Path(path).name, got, raw.decode("utf-8")
        self.pair_a = self._one(r"\* H1 SUPPORTED and H1-F SUPPORTED-F: '([^'\n]+)'")
        self.pair_b = self._one(r"\* H1 SUPPORTED and H1-F NOT SHOWN-F: '([^'\n]+)'")
        for t in (self.pair_a, self.pair_b):
            if "[L, U]" not in t or "[L_F, U_F]" not in t:
                raise Refused("a fixed sentence of 7.1b no longer holds the placeholders [L, U] and [L_F, U_F]")
        self.small = self._one(r'carries the sentence "(below the 1-point threshold of `docs/LOW_RING\.md` 0\.9)"')
        self.s75 = self._one(r"carries the sentence: (new plates and captures of the same 135 food meshes as the first sealed set; [^\n]*?rehearsal of S18\))\.")
        s9 = self._one(r"word for word as in the sentence of 7\.5: (all 27 families were read in development; [^\n]*?rehearsal of S18\))\.")
        if self.s75.split("set; ", 1)[1] != s9:
            raise Refused("the sentence of 7.5 and its copy in section 9 are not identical")
        self.sec75 = self._one(r"^(Only the labels of this section, with N, the interval and the flags, may be used for a claim[^\n]*)$", re.M)
        self.ships_def = self._one(r'^("Ships" means: the configuration that the thesis names as its final system for the foods of this study\. No statement about other foods rests on this run\.)$', re.M)
        self.no_other_foods = "No statement about other foods rests on this run."
        if self.no_other_foods not in self.ships_def:
            raise Refused("7.4 no longer says that no statement about other foods rests on this run")
        self.row4 = self._one(r"\| NOT TESTED \(8\.4\) \| \| \| (nothing is decided by this test; FROZEN-1 stays the system and the thesis says \"not decided\") \|")
        self.calories = self._one(r"(Whatever ships, its calories are those of FROZEN-1 \(2\.3\)\.)")
        self.whatif = self._one(r"(The thesis states this next to the volume result, with the read-outs S17 and S18 \(what-if tables: what each volume arm gives with prices that match the reported volume\)\.)")
        self.s17s18 = self._one(r"(S17 and S18 are no input to 7\.1 to 7\.4, and no configuration with a density line or a price table is named as shipped on their strength\.)")
        self.no_config = self._one(r"(No configuration outside the rows of this table is named as the final system on the strength of this run, whatever D7, S17, S18, S19 or any other exploratory row shows; [^\n]*?candidate for a later registered test\.)")
        self.record_seed0 = self._one(r"(The label of record of every hypothesis is the one at seed 0; S16 changes no label\.)")
        self.rule37 = self._one(r"(The quoted table is the one whose ship decision comes first in the order FROZEN-1, then C1 or C2, then FROZEN-2\. [^\n]*?no component ships on a disputed table\. A table whose ship decision is \"not decided\" ranks with FROZEN-1; if neither table has a U of D1, the first printed table is quoted\.)")
        self.both_tables = self._one(r"(Where they differ, the thesis quotes every label, flag, interval and the ship decision from ONE of the two tables, and the other is published beside it\.)")
        self.first_table = self._one(r"(The first table that the arm scorer prints is the result of this test\. The one exception is the case this paragraph defines: a declared bug whose corrected table differs; then the quoted table is chosen by the rule below\.)")
        self.dev_sentence = self._one(r"(Any deviation from this text is listed in `docs/CONFIRM2_RESULTS\.md` with the reason; the labels are computed as pre-registered regardless\.)")
        self.rep_rule = self._one(r"(R1 to R5: the first test's label rules\. Next to each label of R1 to R5 [^\n]*?None of these words says anything about foods other than the 135 meshes\.)")
        self.r6_rule = self._one(r"(R6, the replication of a development result: SUPPORTED if U < 0, NOT SHOWN otherwise\.)")
        self.mirror_sentence = self._one(r"(A difference between the recomputation and a quantity computed by a module named in the precedence paragraph of 1\.2 is no scorer bug when that module[^\n]*?If the arm scorer feeds the module other inputs, it is a scorer bug\.)")
        self.bug_def = self._one(r"(A scorer bug is a place where the printed table differs[^\n]*?before any corrected number exists\.)")
        self.disagree_rule = self._one(r"(the two intervals disagree about 0 when exactly one of U < 0 and U_F < 0 holds\.)")
        self.fam_nt = self._one(r'(When H1 is NOT TESTED, H1-F is NOT TESTED as well: the family line reads "not computed" and no sentence of this section is attached\.)')
        self.pair_none = self._one(r"(Otherwise the pair is printed and no sentence of this section is attached; the 7\.5 sentence still goes with the label\.)")
        self.s18_when = self._one(r"\* \*When\.\* (S18 is computed after the run from the published rows by the script hashed in the seal, once, into a directory that must not exist\.)")
        s5 = self._section(r"^## 5\. Pre-specified sensitivity rows[^\n]*\n", r"^## 6\.")
        self.srows = {}
        for m in re.finditer(r"^(\| (S\d+[a-z]?(?:, S\d+[a-z]?)*) \| [^\n]*\|)$", s5, re.M):
            for sid in m.group(2).split(", "):
                self.srows[sid] = m.group(1)
        if not all(k in self.srows for k in ("S1", "S2", "S3", "S10", "S12b", "S17", "S18", "S19")):
            raise Refused("the table of the sensitivity rows (section 5) was not found")
        m = re.search(r"^\| H1 \| flags of T2\(C1\) \| HA3 \| ships \|\n(?:\|.*\|\n?){5}", self.text, re.M)
        self.ship_table = m.group(0).rstrip("\n").splitlines() if m else []
        if len(self.ship_table) != 6:
            raise Refused("the ship table of 7.4 was not found with its four rows")
        s9t = self._section(r"^## 9\. Limits[^\n]*\n", r"^## 10\. Threats")
        self.limits = [ln for ln in s9t.splitlines() if ln.startswith("* ")]
        s10t = self._section(r"^## 10\. Threats[^\n]*\n", r"^---$")
        self.threats = [ln for ln in s10t.splitlines() if re.match(r"\d+\. \*\*", ln)]
        if not self.limits or not self.threats:
            raise Refused("sections 9 and 10 of the pre-registration were not found")

    def _one(self, pattern: str, flags: int = 0) -> str:
        ms = list(re.finditer(pattern, self.text, flags))
        if len(ms) != 1:
            raise Refused(f"the pre-registration text holds {len(ms)} matches (not one) of the anchor {pattern[:70]}")
        return ms[0].group(1)

    def _section(self, start: str, end: str) -> str:
        a = re.search(start, self.text, re.M)
        if not a:
            raise Refused(f"section anchor {start[:40]} not found")
        b = re.search(end, self.text[a.end():], re.M)
        return self.text[a.end(): a.end() + (b.start() if b else len(self.text))]


# ------------------------------------------------------------------------------------------------------------------------------ the inputs
class Inputs:
    def __init__(self, arms, compare, first=(), arms_md=None, recompute=None, deviations=None, corrected=None, corrected_md=None, declaration=None):
        self.files = []
        self.arms = self._json("summary_arms.json (first printed table)", arms)
        self.compare = self._json("comparison report of the independent recomputation", compare)
        self.arms_md = self._text("summary_arms.md (first printed table)", arms_md) if arms_md else None
        self.first = {}
        for spec in first:
            root, _, p = str(spec).partition("=")
            self.first[root] = self._json(f"first scorer summary.json, root {root}", p)
        self.recompute = self._json("recompute.json", recompute) if recompute else None
        self.deviations = self._json("deviations file", deviations) if deviations else None
        self.corrected = self._json("summary_arms.json (corrected table)", corrected) if corrected else None
        self.corrected_md = self._text("summary_arms.md (corrected table)", corrected_md) if corrected_md else None
        self.declaration = self._json("declaration of the scorer bug", declaration) if declaration else None

    def _read(self, role, path):
        b = Path(path).read_bytes()
        self.files.append((role, Path(path).name, sha256_bytes(b)))
        return b

    def _json(self, role, path):
        return json.loads(self._read(role, path).decode("utf-8"))

    def _text(self, role, path):
        return self._read(role, path).decode("utf-8")

    def all_json(self):
        return [x for x in (self.arms, self.compare, self.recompute, self.deviations, self.corrected, self.declaration, *self.first.values()) if x is not None]


# ------------------------------------------------------------------------------------------------------------------------------ derivations (the rules of 7.1, 7.2, 7.3, 7.4, 3.7), used to check the inputs
def derive_h1(r: dict) -> str:
    if r.get("tested") is False or not all(fin(r.get(k)) for k in ("point", "lo", "hi")):
        return "NOT TESTED"
    if r["hi"] < 0:
        return "SUPPORTED"
    return "NOT SUPPORTED" if r["lo"] > NOT_SUPPORTED_MARGIN else "INCONCLUSIVE"


def derive_ha(r: dict) -> str:
    if r.get("tested") is False or "p_holm" not in r or not fin(r.get("point")):
        return "NOT TESTED"
    if r["p_holm"] < ALPHA and r["point"] < 0:
        return "SUPPORTED"
    if r["p_holm"] < ALPHA and r["point"] > 0:
        return "REVERSED"
    return "NOT SHOWN"


def holm(ps: list) -> list:
    m, order, adj, run = len(ps), sorted(range(len(ps)), key=lambda i: (ps[i], i)), [0.0] * len(ps), 0.0
    for rank, i in enumerate(order, start=1):
        run = max(run, (m - rank + 1) * ps[i])
        adj[i] = min(1.0, run)
    return adj


def raised_flags(f: dict, ns) -> list:
    out = []
    for n in ns:
        r = f.get(str(n))
        if r is None:
            out.append(n)
        elif n == 5 and not r.get("applies", True):
            continue
        elif not r.get("evaluated", True):
            out.append(n)
        elif (r.get("holds") if n == 5 else r["lo"] > 0):
            out.append(n)
    return out


def derive_rep(r: dict) -> tuple:
    """7.2: (label comparison, word) of a replication row from the two labels and the interval of the difference; (None, None) for a row that was not computed."""
    d, lab, flab = r.get("difference"), r.get("label"), r.get("first_test_label")
    if lab in (None, "NOT TESTED") or flab is None:
        return None, None
    same = lab == flab
    cmp_ = "SAME LABEL" if same else "DIFFERENT LABEL"
    if not isinstance(d, dict):
        return cmp_, None                                                                           # an estimate or interval is missing on one side: the label comparison only
    inc0 = d["lo"] <= 0 <= d["hi"]
    word = "REPLICATED" if same and inc0 else ("NOT REPLICATED" if not same and not inc0 else ("LABELS DIFFER, ESTIMATES CONSISTENT" if not same else "SAME LABEL, ESTIMATES DIFFER"))
    return cmp_, word


def derive_ship(h1: str, flags: dict, hyp: dict, medians: dict) -> tuple:
    if h1 == "NOT TESTED":
        return 4, "not decided", None
    t2 = raised_flags(flags.get("T2_C1", {}), (1, 2, 3, 4, 5))
    if h1 == "SUPPORTED" and not t2 and hyp["HA3"]["label"] != "REVERSED":
        return 1, "FROZEN-2", "T2_C1"
    row = 2 if h1 == "SUPPORTED" else 3
    cands = [a for a, hid in (("C1", "HA1"), ("C2", "HA2")) if hyp[hid]["label"] == "SUPPORTED" and not raised_flags(flags.get(a, {}), (1, 2, 3, 4))]
    if not cands:
        return row, "FROZEN-1", "R0"
    best = cands[0]
    for a in cands[1:]:
        if medians[a] < medians[best]:
            best = a
    return row, f"chain with {best}", best


def fb_k(t: dict, root: str) -> int:
    s = (t.get("stage1") or {}).get(root)
    return int(s["plates_failing"]) if s and s.get("status") == "FALLBACK" else 0


def plates_on_fallback(k: int) -> str:
    return f"{k} plate on the fallback" if k == 1 else f"{k} plates on the fallback"                  # the arm scorer's wording for k = 1 (its reading of version 6)


def fb_words(t: dict, roots) -> str:
    named = [(r, fb_k(t, r)) for r in roots]
    named = [(r, k) for r, k in named if k > 0]
    if not named:
        return ""
    if len(roots) == 1:
        return f"with {plates_on_fallback(named[0][1])}"
    return "; ".join(f"with {plates_on_fallback(k)} ({r})" for r, k in named)


def ship_reads(arm) -> tuple:
    return ("main", "v3b_nom") + (("rep2", "rep3") if arm == "T2_C1" else ())


def s13_body(r: dict, flag=None) -> str:
    """One S13 record of a label, flag or ship decision of one root: what the analysis without the plates on the fallback gives (a sensitivity row: it changes no label of record)."""
    parts = []
    lo, hi = r.get("lo", r.get("L_F")), r.get("hi", r.get("U_F"))
    if fin(r.get("point")) and fin(lo) and fin(hi):
        parts.append(f"{f2(r['point'])} [{f2(lo)}, {f2(hi)}]")
    elif fin(lo) and fin(hi):
        parts.append(f"[{f2(lo)}, {f2(hi)}]")
    if isinstance(r.get("label"), str):
        parts.append("label " + lower_labels(r["label"]))
    if flag in (1, 2, 3, 4) and fin(lo):
        parts.append("raised" if lo > 0 else "not raised")
    elif flag == 5 and isinstance(r.get("holds"), bool):
        parts.append("raised" if r["holds"] else "not raised")
    if isinstance(r.get("ships"), str):
        parts.append("ship decision " + r["ships"])
    if isinstance(r.get("recommended"), bool):
        parts.append("recommended" if r["recommended"] else "not recommended")
    if isinstance(r.get("plates_left_out"), list):
        parts.append("plates left out: " + (", ".join(str(x) for x in r["plates_left_out"]) or "none"))
    return "; ".join(parts) if parts else "an empty record"


def s13_beside(t: dict, rec, roots, flag=None, of: str = "") -> str:
    """S13 beside a label, flag or ship decision: the record's own `s13` (root -> record), one entry for each root of `roots` that has plates on the fallback, and the key `all` where
    several roots are on the fallback.  Where the input holds none: "S13: not in the inputs"."""
    ks = [r for r in roots if fb_k(t, r) > 0]
    if not ks:
        return ""
    s = rec.get("s13") if isinstance(rec, dict) else None
    if not isinstance(s, dict) or not s:
        return f"S13{of}: not in the inputs"
    parts = [f"S13{of} ({r}): " + (s13_body(s[r], flag) if isinstance(s.get(r), dict) else "not in the inputs") for r in ks]
    if len(ks) > 1 and isinstance(s.get("all"), dict):
        parts.append(f"S13{of} (all these roots together): " + s13_body(s["all"], flag))
    return "; ".join(parts)


def h1f_s13(t: dict) -> str:
    H = t["hypotheses"]["H1"]
    if not fb_words(t, READS["H1-F"]) or base_label(H.get("label", "NOT TESTED")) == "NOT TESTED":
        return ""
    return "; " + s13_beside(t, H.get("h1f") or {}, READS["H1-F"], of=" of H1-F")


def validate(t: dict) -> list:
    """The inconsistencies of one arm-scorer table with the rules of the pre-registration (empty list: none)."""
    bad = []
    try:
        h = t["hypotheses"]
        H1 = h["H1"]
        base = base_label(H1.get("label", "NOT TESTED"))
        if base != derive_h1(H1):
            bad.append(f"H1: the label {base} is not the label {derive_h1(H1)} that its interval gives under section 7.1")
        small = base == "SUPPORTED" and fin(H1.get("point")) and abs(H1["point"]) < SMALL
        if small != (" below" in str(H1.get("label"))):
            bad.append("H1: the sentence of 7.1 for a SUPPORTED change below the threshold is missing or present against the rule")
        f = H1.get("h1f") or {}
        want = "NOT TESTED" if base == "NOT TESTED" else ("SUPPORTED-F" if f.get("U_F") is not None and f["U_F"] < 0 else "NOT SHOWN-F")
        if f.get("label", "NOT TESTED") != want:
            bad.append(f"H1-F: the label {f.get('label')} is not the label {want} that U_F gives under section 7.1b")
        ps = [h[k].get("p_used", 1.0) for k in ("HA1", "HA2", "HA3", "HA4", "HA5")]
        adj = holm(ps)
        for i, k in enumerate(("HA1", "HA2", "HA3", "HA4", "HA5")):
            r = h[k]
            if r["label"] != derive_ha(r):
                bad.append(f"{k}: the label {r['label']} is not the label {derive_ha(r)} that its adjusted p and point estimate give under section 7.2")
            if "p_holm" not in r:
                continue                                                                                   # a contrast that was not computed carries no Holm value
            if not math.isclose(r["p_holm"], adj[i], rel_tol=1e-9, abs_tol=1e-12):
                bad.append(f"{k}: the adjusted p {r.get('p_holm')} is not the Holm value {adj[i]}")
            rank = sorted(range(5), key=lambda j: (ps[j], j)).index(i) + 1
            if r.get("holm_rank") != rank or not math.isclose(r.get("holm_threshold", -1), ALPHA / (5 - rank + 1), rel_tol=1e-9):
                bad.append(f"{k}: the Holm rank or threshold is not the one the p-values give")
        ha3 = h["HA3"]
        if "n_changed_found" in ha3 and (ha3.get("tested") is not False) != (ha3["n_changed_found"] >= MIN_CHANGED and ha3["n_changed_scenes"] >= MIN_SCENES):
            bad.append("HA3: tested or not tested against the rule of 4.1 (20 changed found items from 8 scenes)")
        if h["R6"]["label"] != "NOT TESTED" and h["R6"]["label"] != ("SUPPORTED" if fin(h["R6"].get("hi")) and h["R6"]["hi"] < 0 else "NOT SHOWN"):
            bad.append("R6: the label is not the one its upper end gives under section 7.2")
        for arm in ("T2_C1", "C1", "C2"):
            f = (t.get("flags") or {}).get(arm, {})
            ns = (1, 2, 3, 4, 5) if arm == "T2_C1" else (1, 2, 3, 4)
            if base != "NOT TESTED" and sorted(raised_flags(f, ns)) != sorted(n for n in set(f.get("flagged", [])) if n in ns):
                bad.append(f"flags of {arm}: the flagged list is not the one the flag records give")
        for rid, r in (t.get("replication") or {}).items():
            if (r.get("label_comparison"), r.get("word")) != derive_rep(r):
                bad.append(f"{rid}: the label comparison and the word are not those that 7.2 gives for its two labels and the interval of the difference")
            d, ft = r.get("difference"), r.get("first_test") or {}
            if isinstance(d, dict):
                se = math.hypot((r["hi"] - r["lo"]) / 2 / 1.96, (ft["hi"] - ft["lo"]) / 2 / 1.96)
                for nm, got, want in (("point", d["point"], r["point"] - ft["point"]), ("se", d["se"], se), ("lo", d["lo"], d["point"] - 1.96 * se), ("hi", d["hi"], d["point"] + 1.96 * se)):
                    if not math.isclose(got, want, rel_tol=1e-9, abs_tol=1e-12):
                        bad.append(f"{rid}: the {nm} of the difference ({got}) is not the one that 7.2 gives ({want})")
        row, ships, arm = derive_ship(base, t.get("flags") or {}, h, t.get("medians_strict_item_error") or {})
        s = t["ship"]
        if (s.get("table_row"), s.get("ships")) != (row, ships) or s.get("ships") not in SHIPS:
            bad.append(f"ship: the table says row {s.get('table_row')}, {s.get('ships')}; the rules of 7.4 give row {row}, {ships}")
        for r, s1 in (t.get("stage1") or {}).items():
            n = s1["plates"]
            lp, lf = (2 * n) // 100, (10 * n) // 100
            want = "NOT TESTED" if (not s1["median_equal"] or s1["plates_failing"] > lf) else ("PASSED" if s1["plates_failing"] <= lp else "FALLBACK")
            if s1["status"] != want or s1.get("limit_pass") != lp or s1.get("limit_fallback") != lf:
                bad.append(f"stage 1 of {r}: the status or the limits are not those of section 3.7")
    except (KeyError, TypeError, IndexError, ValueError) as e:
        bad.append(f"the table lacks a field that the generator reads: {type(e).__name__} {e}")
    return bad


def md_labels(md: str) -> dict:
    out = {}
    for ln in md.splitlines():
        m = re.match(r"\|\s*(H1|HA[1-5]|R6)\s*\|", ln)
        if m:
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            out[m.group(1)] = cells[-1].replace("*", "").strip()
    return out


def check_md(t: dict, md: str) -> list:
    bad = []
    got = md_labels(md)
    for k in ("H1", "HA1", "HA2", "HA3", "HA4", "HA5", "R6"):
        lab = t["hypotheses"][k]["label"]
        if k not in got or not got[k].startswith(lab):
            bad.append(f"summary_arms.md prints {got.get(k)} for {k}, summary_arms.json holds {lab}")
    return bad


def choose(t0: dict, t1: dict) -> tuple:
    """Which of two tables is quoted under section 3.7 (the text as of version six): (index, override of the ship decision or None, the reason).  The order is FROZEN-1, then C1 or C2, then FROZEN-2; a table whose
    ship decision is "not decided" ranks with FROZEN-1.  Alike in rank and the same system (or one of them "not decided"): the larger upper end U of D1, a table that has a U above
    one that has none (the text says only: if neither table has a U of D1, the first printed table is quoted), and the first printed table where the ends are equal."""
    s = (t0["ship"]["ships"], t1["ship"]["ships"])
    for x in s:
        if x not in RANK and x != "not decided":
            raise Refused(f"the ship decision {x} is not one that section 7.4 gives")
    rk = [0 if x == "not decided" else RANK[x] for x in s]
    if rk[0] != rk[1]:
        q = 0 if rk[0] < rk[1] else 1
        extra = " (a decision of \"not decided\" ranks with FROZEN-1)" if "not decided" in s else ""
        return q, None, f"its ship decision ({s[q]}) comes before the other ({s[1 - q]}) in the order FROZEN-1, then C1 or C2, then FROZEN-2{extra}"
    if s[0] != s[1] and rk[0] == 1:
        return 0, "FROZEN-1", f"one table names {s[0]} and the other {s[1]}, so the first printed table is quoted for every label, flag and interval and the decision is FROZEN-1"
    u = [t["hypotheses"]["H1"].get("hi") for t in (t0, t1)]
    has = [fin(x) for x in u]
    if not any(has):
        return 0, None, "neither table has an upper end U of D1, so the first printed table is quoted"
    if has[0] != has[1]:
        q = 0 if has[0] else 1
        return q, None, f"the two ship decisions ({s[0]}, {s[1]}) rank alike and only this table has an upper end U of D1 ({f2(u[q])})"
    if u[0] != u[1]:
        q = 0 if u[0] > u[1] else 1
        return q, None, f"both tables name {s[0]} and its upper end U of D1 ({f2(u[q])}) is the larger ({f2(u[1 - q])} in the other)"
    return 0, None, f"both tables name {s[0]} and the upper ends U of D1 are equal, so the first printed table is quoted"


# ------------------------------------------------------------------------------------------------------------------------------ the context of one document
class Ctx:
    def __init__(self, spec: Spec, inp: Inputs, sample: bool = False):
        self.spec, self.inp, self.sample = spec, inp, bool(sample)
        self.tables = [inp.arms] + ([inp.corrected] if inp.corrected is not None else [])
        self.bug = inp.corrected is not None
        if self.bug != (inp.declaration is not None):
            raise Refused("a corrected table needs the declaration of the scorer bug, and a declaration needs the corrected table (section 3.7)")
        self.notes = []
        for i, t in enumerate(self.tables):
            bad = validate(t)
            if bad and not (self.bug and i == 0):
                raise Refused("the inputs contradict the pre-registration: " + "; ".join(bad))
        if inp.arms_md is not None:
            bad = check_md(inp.arms, inp.arms_md)
            if bad:
                raise Refused("; ".join(bad))
        if inp.corrected_md is not None and inp.corrected is not None:
            bad = check_md(inp.corrected, inp.corrected_md)
            if bad:
                raise Refused("; ".join(bad))
        for root, fs in inp.first.items():
            role = ((inp.arms.get("roots") or {}).get(root) or {}).get("role")
            pub = ((inp.arms.get("published") or {}).get(role) or {}).get("absolute", {}).get("FROZEN1", {}).get("median_ape")
            mine = (fs.get("absolute") or {}).get("FROZEN1", {}).get("median_ape")
            if pub and mine and not math.isclose(pub[0], mine[0], rel_tol=1e-12, abs_tol=1e-12):
                raise Refused(f"root {root}: the arm scorer's copy of the first scorer's median error differs from the file of the first scorer")
        self.q, self.override, self.why = choose(self.tables[0], self.tables[1]) if self.bug else (0, None, "")
        self.t = self.tables[self.q]
        row, ships, arm = derive_ship(base_label(self.t["hypotheses"]["H1"].get("label", "NOT TESTED")), self.t.get("flags") or {}, self.t["hypotheses"], self.t.get("medians_strict_item_error") or {})
        self.final = {"row": row, "ships": self.override or ships, "arm": "R0" if self.override else arm}
        self.rows = (row, ships)
        pair = (self.t["hypotheses"]["H1"].get("pair") or {}).get("sentence")
        f = h1_facts(self.t)
        mine = pair_sentence(spec, f)
        if pair and mine and pair != mine:
            self.notes.append("The arm scorer printed its own wording of the fixed sentence of section 7.1b; the document uses the wording of the pre-registration.")
        sc = (self.t["hypotheses"]["H1"].get("pair") or {}).get("disagree_about_0")
        if sc is not None and f["LF"] is not None and f["lab"] != "NOT TESTED" and bool(sc) != ((f["hi"] < 0) != (f["UF"] < 0)):
            self.notes.append("The arm scorer's flag on whether the two intervals disagree about 0 differs from the rule of section 7.1b (exactly one of U < 0 and U_F < 0 holds).")

    def expected(self, i: int) -> dict:
        t, h = self.tables[i], self.tables[i]["hypotheses"]
        f = h1_facts(t)
        lab = {"H1": f["lab"], "H1-F": f["flab"], "R6": h["R6"]["label"]}
        lab.update({k: h[k]["label"] for k in ("HA1", "HA2", "HA3", "HA4", "HA5")})
        reps = t.get("replication") or {}
        lab.update({k: r.get("label") for k, r in reps.items()})
        return {"labels": lab, "words": {k: fb_words(t, r) for k, r in READS.items()}, "fam": fam_line(f),
                "rep": {k: {"first test label": r.get("first_test_label"), "label comparison": r.get("label_comparison"), "word": r.get("word")} for k, r in reps.items()}}


# ------------------------------------------------------------------------------------------------------------------------------ templates
def h1_facts(t: dict) -> dict:
    H = t["hypotheses"]["H1"]
    full = H.get("label", "NOT TESTED")
    base = base_label(full)
    f = H.get("h1f") or {}
    tested = base != "NOT TESTED"
    return {"lab": base, "full": full, "small": tested and base == "SUPPORTED" and abs(H["point"]) < SMALL, "point": H.get("point"), "lo": H.get("lo"), "hi": H.get("hi"), "n": H.get("n"),
            "p": H.get("p"), "LF": f.get("L_F") if tested else None, "UF": f.get("U_F") if tested else None, "flab": f.get("label", "NOT TESTED") if tested else "NOT TESTED",
            "N": t["hypotheses"].get("N_scenes")}


def fam_line(f: dict) -> str:
    if f["flab"] == "NOT TESTED" or f["LF"] is None:
        return "families as units: not computed, H1-F: **NOT TESTED**"
    return f"families as units: [{f2(f['LF'])}, {f2(f['UF'])}], H1-F: **{f['flab']}**"


def pair_sentence(spec: Spec, f: dict):
    if f["lab"] != "SUPPORTED" or f["LF"] is None:
        return None
    tpl = spec.pair_a if f["flab"] == "SUPPORTED-F" else (spec.pair_b if f["flab"] == "NOT SHOWN-F" else None)
    if tpl is None:
        return None
    return tpl.replace("[L, U]", f"[{f2(f['lo'])}, {f2(f['hi'])}]").replace("[L_F, U_F]", f"[{f2(f['LF'])}, {f2(f['UF'])}]")


def agree_sentence(f: dict):
    """Section 7.1b (the text as of version six): the two intervals disagree about 0 when exactly one of U < 0 and U_F < 0 holds.  With H1 NOT TESTED no sentence of 7.1b is attached (None)."""
    if f["lab"] == "NOT TESTED" or f["LF"] is None:
        return None
    dis = (f["hi"] < 0) != (f["UF"] < 0)
    a, b = pos0(f["lo"], f["hi"]), pos0(f["LF"], f["UF"])
    return f"The two intervals {'disagree' if dis else 'agree'} about 0 (U = {f2(f['hi'])}, U_F = {f2(f['UF'])}): the interval with scenes as the unit {a}; the interval with families as the unit {b}."


def h1_cell(t: dict, spec: Spec) -> str:
    f = h1_facts(t)
    w = fb_words(t, READS["H1"])
    small = f" {spec.small}" if f["small"] else ""
    return f"**{f['lab']}**{small}" + (f" {w}; {s13_beside(t, t['hypotheses']['H1'], READS['H1'])}" if w else "") + f"; {fam_line(f)}" + h1f_s13(t)


def h1_phrase(t: dict, spec: Spec) -> str:
    f = h1_facts(t)
    w = fb_words(t, READS["H1"])
    small = f" {spec.small}" if f["small"] else ""
    return f"H1 is **{f['lab']}**{small}" + (f" {w}; {s13_beside(t, t['hypotheses']['H1'], READS['H1'])}" if w else "") + f"; {fam_line(f)}" + h1f_s13(t)


def ha_phrase(t: dict, k: str) -> str:
    w = fb_words(t, READS[k]) if k in READS else ""
    return f"{k} is **{t['hypotheses'][k]['label']}**" + (f" {w}; {s13_beside(t, t['hypotheses'][k], READS[k])}" if w else "")


def ha_cell(t: dict, k: str) -> str:
    w = fb_words(t, READS[k]) if k in READS else ""
    return f"**{t['hypotheses'][k]['label']}**" + (f" {w}; {s13_beside(t, t['hypotheses'][k], READS[k])}" if w else "")


def flag_text(t: dict, arm: str) -> str:
    f = (t.get("flags") or {}).get(arm, {})
    raised = sorted(raised_flags(f, (1, 2, 3, 4, 5) if arm == "T2_C1" else (1, 2, 3, 4)))
    if not raised:
        return "none raised"
    return "raised: " + ", ".join(f"flag {n}" + (" (cannot be evaluated, counts as raised)" if not (f.get(str(n)) or {}).get("evaluated", True) else "") for n in raised)


def flag_cell(t: dict, arm: str, n: int) -> str:
    r = ((t.get("flags") or {}).get(arm) or {}).get(str(n))
    if n == 5 and arm != "T2_C1":
        return "not defined (arm without the cap)"
    if r is None:
        return "not recorded: counts as raised"
    if not r.get("evaluated", True):
        body = "cannot be evaluated: counts as raised"
    elif n == 5:
        if not r.get("applies", True):
            body = f"does not apply: {r['n_changed']} changed items, at least {r['min_changed']} are needed; not raised"
        else:
            body = f"{r['n_worse10']} of {r['n_changed']} changed items worse than without the cap (share {f3(r['share'])}, limit {f3(r['limit'])}): " + ("raised" if r.get("holds") else "not raised")
    else:
        body = f"{ival(r)}: " + ("raised" if r["lo"] > 0 else "not raised")
    w = fb_words(t, FLAG_READS[n])
    if w:
        body += f"; {w}; " + s13_beside(t, r, FLAG_READS[n], flag=n)
    return body


def replication_lines(t: dict, spec: Spec) -> list:
    reps = t.get("replication") or {}
    if not reps:
        return ["", "The replication rows are not in the inputs."]
    box = lambda x: f"**{x}**" if x else "not computed"
    L = ["", "### Replication of the first test (section 7.2)", "", "| id | first test | point [interval] | first test: point [interval] | difference, this test minus the first test | label | first test label | label comparison | word |", "|---|---|---|---|---|---|---|---|---|"]
    for rid, r in reps.items():
        ft, d = r.get("first_test") or {}, r.get("difference")
        est = ival(r) if all(fin(r.get(x)) for x in ("point", "lo", "hi")) else "not computed"
        fest = ival(ft) if all(fin(ft.get(x)) for x in ("point", "lo", "hi")) else "not recorded"
        dif = f"{f2(d['point'])} [{f2(d['lo'])}, {f2(d['hi'])}], SE {f2(d['se'])}" if isinstance(d, dict) else "not computed"
        L.append(f"| {rid} | F{r['first_test_id']} | {est} | {fest} | {dif} | {box(r.get('label'))} | {box(r.get('first_test_label'))} | {box(r.get('label_comparison'))} | {box(r.get('word'))} |")
    return L + ["", f"> {spec.rep_rule}", f"> {spec.r6_rule}"]


def blocker_text(t: dict, entry: str, spec: Spec) -> str:
    f = h1_facts(t)
    m = re.match(r"^H1 (.+)$", entry)
    if m:
        if base_label(m.group(1)) != f["lab"]:
            raise Refused(f"the blocker '{entry}' names an H1 label that is not the label of H1")
        return h1_phrase(t, spec)
    m = re.match(r"^(HA[1-5]) (" + _LAB + r")$", entry)
    if m:
        if t["hypotheses"][m.group(1)]["label"] != m.group(2):
            raise Refused(f"the blocker '{entry}' names a label that is not the label of {m.group(1)}")
        return ha_phrase(t, m.group(1))
    m = re.match(r"^flag (\d) of (.+?)( \(cannot be evaluated: counts as raised\))?$", entry)
    if m:
        return f"flag {m.group(1)} of {m.group(2)} " + ("cannot be evaluated and counts as raised" if m.group(3) else "is raised")
    raise Refused(f"the blocker '{entry}' is not one of the forms of the ship table")


def captures_line(t: dict, final: dict) -> str:
    tc = t["ship"].get("three_captures") or {}
    if not tc:
        return "Three captures: the recommendation is not recorded in the inputs."
    d = tc.get("d6t")
    tail = f"; the interval of D6t for {ARM_NAME.get(tc.get('arm'), 'the arm')} is {ival(d)}" if isinstance(d, dict) and fin(d.get("point")) else "; D6t is not computed"
    lab = t["hypotheses"][tc["test"]]["label"] if tc.get("test") in t["hypotheses"] else None
    if lab is None or lab != tc.get("test_label"):
        raise Refused("the three-captures test or its label is not the label of the hypothesis")
    s13 = ""
    if tc.get("test") == "HA5" and fb_words(t, READS["HA5"]):
        s13 = "; " + s13_beside(t, (t.get("contrasts") or {}).get("D6t") or {}, READS["HA5"], of=" of D6t") + "; " + s13_beside(t, tc, READS["HA5"], of=" of the recommendation")
    return f"Three captures: {'recommended' if tc.get('recommended') else 'not recommended'} on this evidence. {ha_phrase(t, tc['test'])}{tail}{s13}."


def render(ctx: Ctx) -> str:
    spec, t, inp, f = ctx.spec, ctx.t, ctx.inp, h1_facts(ctx.t)
    h, ship, final = t["hypotheses"], t["ship"], ctx.final
    s75 = f"Every label in this section carries the sentence: {spec.s75}."
    L = []
    if ctx.sample:
        L += ["SAMPLE on made-up rows: this document was generated from the synthetic layout of the arm scorer's tests; no number and no label in it is a result of the second sealed test.", ""]
    L += ["# Results: one scoring of the frozen configuration FROZEN-2 on the second sealed plate set (CONFIRM-2)", "",
          f"Written by `pipeline/tools/c2_results_doc.py` from the files listed in the last section, following the pre-registration `{spec.name}` (sha256 {spec.sha}). Every number and every label below is read from those files, and `check` verifies that. The arm scorer wrote its tables at {t.get('written', 'not recorded')} (schema {t.get('schema', 'not recorded')}).", ""]
    if ctx.bug:
        L += [f"A scorer bug was declared (section 3.7), so two tables exist. All labels, flags, intervals and the ship decision below are quoted from the {'first printed table' if ctx.q == 0 else 'corrected table'}; section 6 prints both.", ""]
    # ---- the first paragraph
    L += ["## Summary", ""]
    words = fb_words(t, READS["H1"])
    if f["lab"] == "NOT TESTED":
        L.append(f"H1 is **NOT TESTED** (section 8.4): D1 was not computed, so it has no interval; {fam_line(f)}.")
    else:
        wtxt = f" {words}; {s13_beside(t, h['H1'], READS['H1'])}" if words else ""
        small = f" {spec.small}" if f["small"] else ""
        L.append(f"H1 is **{f['lab']}**{small} on N = {f['N'] if f['N'] is not None else 'not recorded'} plates ({f['n'] if f['n'] is not None else 'not recorded'} scored items): D1, the median item error of FROZEN-2 minus that of FROZEN-1, is {ival(f)}{wtxt}; {fam_line(f)}{h1f_s13(t)}.")
    ps = pair_sentence(spec, f)
    if ps:
        L.append(ps)
    if agree_sentence(f):
        L.append(agree_sentence(f))
    L.append("Flags (section 7.3): " + "; ".join(f"{ARM_NAME[a]}: {flag_text(t, a)}" for a in ("T2_C1", "C1", "C2")) + ".")
    L.append(ship_sentence(ctx))
    L.append(s75)
    L.append("")
    # ---- 1. H1
    L += ["## 1. Primary hypothesis H1 and its companion H1-F (sections 4.1, 7.1, 7.1b)", "",
          "| id | contrast | point [interval] | p | label |", "|---|---|---|---|---|",
          f"| H1 | D1 | {ival(f) if f['lab'] != 'NOT TESTED' else 'not computed'} | {f4(f['p']) if fin(f['p']) else 'not computed'} | {h1_cell(t, spec)} |", ""]
    if ps:
        L.append(ps)
    L += ([agree_sentence(f), "", f"> {spec.disagree_rule}"] if agree_sentence(f) else [f"> {spec.fam_nt}"])
    if agree_sentence(f) and not ps:
        L.append(f"> {spec.pair_none}")
    L += ["", s75, ""]
    # ---- 2. the other hypotheses
    L += ["## 2. The other hypotheses and the Holm thresholds (sections 4.1, 7.2)", "",
          "| id | contrast | point [interval] | p | adjusted p | Holm rank, threshold | label |", "|---|---|---|---|---|---|---|"]
    for k in ("HA1", "HA2", "HA3", "HA4", "HA5", "R6"):
        r = h[k]
        est = ival(r) if all(fin(r.get(x)) for x in ("point", "lo", "hi")) else "not computed"
        holm_c = f"{r['holm_rank']} of {r['holm_m']}, {f4(r['holm_threshold'])}" if "holm_rank" in r else "none"
        cell = ha_cell(t, k)
        L.append(f"| {k} | {r.get('contrast', CONTRAST_OF[k])} | {est} | {f4(r['p']) if fin(r.get('p')) else 'not computed'} | {f4(r['p_holm']) if fin(r.get('p_holm')) else 'none'} | {holm_c} | {cell} |")
    L.append("")
    for k in ("HA1", "HA2", "HA3", "HA4", "HA5", "R6"):
        L.append(f"* {k} ({h[k].get('contrast', CONTRAST_OF[k])}): {lower_labels(h[k].get('text', 'not recorded'))}")
    ha3 = h["HA3"]
    if "n_changed_found" in ha3:
        L += ["", f"HA3 holds {ha3['n_changed_found']} changed found items from {ha3['n_changed_scenes']} scenes; at least {ha3['min_n']} items from at least {ha3['min_scenes']} scenes are needed to test it (section 4.1)." + (f" HA3 is **NOT TESTED** and enters the Holm family with p = {f4(ha3['p_used'])}." if ha3["label"] == "NOT TESTED" else "")]
    L += replication_lines(t, spec)
    L += ["", f"The Holm thresholds above are the ones applied to the labels (section 4.1). {spec.record_seed0}", "", s75, ""]
    # ---- 3. flags
    L += ["## 3. Flags (section 7.3)", "", "| flag | what | T2(C1) | C1 | C2 |", "|---|---|---|---|---|"]
    whats = {1: "F1: median strict item error, root main", 2: "F2: the same, root v3b_nom", 3: "F3: the same on the large items by true volume, root main", 4: "F4: median per-plate total volume error, root main",
             5: "flag 5: changed items worse than without the cap, root main"}
    for n in (1, 2, 3, 4, 5):
        L.append(f"| {n} | {whats[n]} | " + " | ".join(flag_cell(t, a, n) for a in ("T2_C1", "C1", "C2")) + " |")
    L += ["", "A flag that cannot be evaluated because rows are missing counts as raised (section 7.4).", ""]
    # ---- 4. what ships
    L += ["## 4. What ships (section 7.4)", "", "The ship table of the pre-registration, quoted:", ""] + [f"> {x}" for x in spec.ship_table] + [""]
    L += ship_lines(ctx) + ["", s75, ""]
    # ---- 5. 7.5
    L += ["## 5. What the result may be called (section 7.5), quoted", "", f"> {spec.sec75}", ""]
    # ---- 6. roots
    L += ["## 6. Roots and stage 1 (section 3.7)", "", "| root | role | replay | stage 1 | plates | failed plates | limits (pass, fallback) | words |", "|---|---|---|---|---|---|---|---|"]
    for r, s1 in (t.get("stage1") or {}).items():
        rec = (t.get("roots") or {}).get(r, {})
        L.append(f"| {r} | {rec.get('role', 'not recorded')} | {'yes' if rec.get('replay') else 'no'} | {STATUS_WORDS.get(s1['status'], 'not recorded')} | {s1['plates']} | {s1['plates_failing']} | {s1['limit_pass']}, {s1['limit_fallback']} | "
                 + (f"with {plates_on_fallback(s1['plates_failing'])}" if s1["status"] == "FALLBACK" else "") + " |")
    L.append("")
    for r, s1 in (t.get("stage1") or {}).items():
        rec = (t.get("roots") or {}).get(r, {})
        if s1["status"] == "NOT TESTED":
            L.append(f"* {r}: {lower_labels(rec.get('not_scored') or 'not recorded')}. The rows that read this root are reported as missing (section 8.4).")
        if s1["status"] == "FALLBACK":
            L.append(f"* {r}: the failed plates are {', '.join(s1.get('failing_plates', [])) or 'not recorded'}; they take the fallback of section 2.2 and S13 repeats the analysis without them (section 5).")
    if ctx.bug:
        L += two_tables(ctx)
    # ---- 7. deviations
    L += ["", "## 7. Deviations from the pre-registration (section 8.4)", "", f"> {spec.dev_sentence}", ""]
    devs = list(t.get("deviations") or []) + list(inp.deviations or [])
    if t.get("repair"):
        devs.append({"what": "a repair of the arm scorer (section 3.7) is recorded", "reason": json.dumps(t["repair"], sort_keys=True)})
    for d in devs:
        if isinstance(d, dict):
            L.append(f"* {lower_labels(d.get('id', ''))} {lower_labels(d.get('what', d.get('text', 'not recorded')))}. Reason: {lower_labels(d.get('reason', 'not recorded'))}".replace("*  ", "* "))
        else:
            L.append(f"* {lower_labels(d)}")
    if not devs:
        L.append("No deviation is recorded in the inputs: the arm scorer lists none and no deviations file was given.")
    # ---- 8. recomputation
    c = inp.compare
    cn = c.get("counts", {})
    L += ["", "## 8. Independent recomputation (section 8.2 item 6)", "",
          f"The independent recomputation compared the quantities of the arm scorer's tables with its own. Equal: {cn.get('equal', 0)}; different: {cn.get('different', 0)}; missing in the scorer's file: {cn.get('missing_in_scorer', 0)}; not mapped: {cn.get('unmapped', 0)}; exit code {c.get('exit_code')}."]
    diffs = [r for r in c.get("rows", []) if r.get("status") in ("different", "missing_in_scorer")]
    for r in diffs:
        L.append(f"* {r['name']}: {r['status']} ({r.get('class', 'not recorded')})")
    if diffs:
        L += ["", f"> {spec.mirror_sentence}"]
    L += ["", f"> {spec.first_table}", ""]
    if ctx.notes:
        L += ["## Notes on the inputs", ""] + [f"* {n}" for n in ctx.notes] + [""]
    # ---- 9, 10 quoted
    L += ["## 9. Limits of this run (section 9 of the pre-registration, quoted)", ""] + [f"> {x}" for x in spec.limits] + ["",
          "## 10. Threats to validity (section 10 of the pre-registration, quoted)", ""] + [f"> {x}" for x in spec.threats] + [""]
    # ---- files
    L += ["## 11. Files read", "", "| role | file | sha256 |", "|---|---|---|"] + [f"| {r} | {n} | {s} |" for r, n, s in inp.files]
    L += [f"| pre-registration text | {spec.name} | {spec.sha} |", f"| generator | c2_results_doc.py | {sha256_bytes(Path(__file__).read_bytes())} |", ""]
    seal = t.get("seal") or {}
    L.append(f"The arm scorer's seal record: sha256 {seal.get('seal_sha256', 'not recorded')}, commit {seal.get('seal_commit', 'not recorded')}.")
    return "\n".join(L) + "\n"


def ship_sentence(ctx: Ctx) -> str:
    fin_, t = ctx.final, ctx.t
    if fin_["row"] == 4:
        return f"Ship decision (section 7.4): row 4 of the ship table applies: {ctx.spec.row4}."
    w = fb_words(t, ship_reads(fin_["arm"]))
    return f"Ship decision (section 7.4): row {fin_['row']} of the ship table applies: {ship_name(fin_['ships'])} ships for the foods of this study{(' ' + w) if w else ''}. {ctx.spec.no_other_foods}"


def ship_name(s: str) -> str:
    return {"FROZEN-2": "FROZEN-2 (the chain with T2(C1))", "FROZEN-1": "FROZEN-1"}.get(s, "the " + s)


def ship_lines(ctx: Ctx) -> list:
    t, spec, fin_ = ctx.t, ctx.spec, ctx.final
    ship = t["ship"]
    L = []
    L.append(f"Row {ctx.rows[0]} of the ship table applies. {h1_phrase(t, spec)}. Flags of T2(C1): {flag_text(t, 'T2_C1')}. {ha_phrase(t, 'HA3')}.")
    if ctx.rows[0] == 4:
        L.append(f"In this row, {spec.row4}.")
    else:
        if ctx.rows[0] in (2, 3):
            blockers = ship.get("blocked_by") or []
            L.append("FROZEN-2 does not ship. It is blocked by: " + "; ".join(blocker_text(t, b, spec) for b in blockers) + ".")
            comp = ship.get("component_reasons") or {}
            parts = []
            for arm in ("C1", "C2"):
                why = comp.get(arm)
                parts.append(f"{arm} is admitted" if why == "admitted" else f"{arm} is not admitted" + ("" if not why else " (" + "; ".join(blocker_text(t, x, spec) for x in why.split("; ")) + ")"))
            L.append("The component rule (section 7.4) gives: " + "; ".join(parts) + ".")
        if ctx.override:
            L.append(f"The two tables name different components, so FROZEN-1 ships (section 3.7): no component ships on a disputed table.")
        w2 = fb_words(t, ship_reads(fin_["arm"]))
        L.append(f"{ship_name(fin_['ships'])} ships for the foods of this study{(' ' + w2) if w2 else ''}. {spec.no_other_foods}")
        if w2:
            L.append(s13_beside(t, ship, ship_reads(fin_["arm"]), of=" of the ship decision") + ".")
        L += ["", f"> {spec.ships_def}"]
    L += ["", captures_line(t, fin_), "", spec.calories + " " + spec.whatif, "S17 and S18 are what-if tables; they give no ship status.", "", f"> {spec.s17s18}", f"> {spec.no_config}"]
    return L


def two_tables(ctx: Ctx) -> list:
    spec, inp = ctx.spec, ctx.inp
    t0, t1 = ctx.tables
    d = inp.declaration or {}
    L = ["", "### Both tables (declared scorer bug, section 3.7)", "", "Declaration of the bug:"]
    for k in ("declared_by", "where", "what"):
        L.append(f"* {k.replace('_', ' ')}: {lower_labels(d.get(k, 'not recorded'))}")
    L += ["", f"> {spec.both_tables}", f"> {spec.rule37}", "", f"Quoted table: {'first printed table' if ctx.q == 0 else 'corrected table'}. Reason: {ctx.why}.", "",
          "| id | first printed table | corrected table |", "|---|---|---|"]
    cells = lambda k: [(h1_cell(t, spec) if k == "H1" else ha_cell(t, k)) for t in (t0, t1)]
    for k in ("H1", "HA1", "HA2", "HA3", "HA4", "HA5", "R6"):
        L.append(f"| {k} | " + " | ".join(cells(k)) + " |")
    for a in ("T2_C1", "C1", "C2"):
        L.append(f"| flags of {ARM_NAME[a]} | " + " | ".join(flag_text(t, a) for t in (t0, t1)) + " |")
    L.append("| ship decision | " + " | ".join(t["ship"]["ships"] for t in (t0, t1)) + " |")
    L.append("| upper end U of D1 | " + " | ".join(f2(t["hypotheses"]["H1"]["hi"]) if fin(t["hypotheses"]["H1"].get("hi")) else "not computed" for t in (t0, t1)) + " |")
    return L + ["", f"Every label in this section carries the sentence: {spec.s75}."]


# ------------------------------------------------------------------------------------------------------------------------------ the audits
def number_pool(objs) -> tuple:
    ints, dec = set(), {k: set() for k in range(0, 11)}

    def add(x):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            return
        xf = float(x)
        if xf == int(xf) and abs(xf) < 1e15:
            ints.add(int(xf))
        for nd in dec:
            dec[nd].add(float(f"{xf:.{nd}f}"))

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(str(k))
                walk(v)
        elif isinstance(o, (list, tuple)):
            for v in o:
                walk(v)
        elif isinstance(o, str):
            for m in NUM_RE.finditer(o):
                add(float(m.group()) if "." in m.group() else int(m.group()))
        else:
            add(o)

    for o in objs:
        walk(o)
    return ints, dec


def table_cells(line: str) -> list:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def fixed_inline(ctx: Ctx) -> list:
    spec = ctx.spec
    out = [spec.s75, spec.small, spec.no_other_foods, spec.calories, spec.whatif, spec.row4, spec.record_seed0, spec.dev_sentence]
    for t in ctx.tables:
        for f in (h1_facts(t),):
            for s in (pair_sentence(spec, f),):
                if s:
                    out.append(s)
    return sorted(set(out), key=len, reverse=True)


def audit(text: str, ctx: Ctx, regen: bool = True) -> list:
    spec, F = ctx.spec, []
    lines = text.split("\n")
    body = [ln for ln in lines if not ln.startswith("#") and not ln.startswith(">")]
    tok = "\n".join(body)
    strip = lambda s: _strip_fixed(s, fixed_inline(ctx))
    # QUOTE: every quoted line is a line of the pre-registration, word for word
    for ln in lines:
        if ln.startswith("> ") and ln[2:] not in spec.text:
            F.append(("QUOTE", f"a quoted line is not in the pre-registration: {ln[:90]}"))
    # INPUT_HASH
    files = {(r, n): s for r, n, s in ctx.inp.files}
    seen = {}
    for ln in lines:
        if ln.startswith("| ") and ln.count("|") == 4:
            c = table_cells(ln)
            if re.fullmatch(r"[0-9a-f]{64}", c[2]):
                seen[(c[0], c[1])] = c[2]
    for k, v in files.items():
        if seen.get(k) != v:
            F.append(("INPUT_HASH", f"the file {k[1]} ({k[0]}) is not listed with its sha256 {v}"))
    # LABEL, FAMILY_LINE, FALLBACK: read the labels back out of the document
    colmap = {"label": ctx.q, "first printed table": 0, "corrected table": 1}
    rep_exp = ctx.expected(ctx.q)["rep"]
    header = None
    for ln in lines:
        if ln.startswith("#") or ln.startswith(">"):
            continue
        if ln.startswith("|"):
            cells = table_cells(ln)
            if header is None:
                header = cells
                continue
            if set("".join(cells)) <= set("-: "):
                continue
            ident, pairs = cells[0], []
            for j, c in enumerate(cells[1:], 1):
                col = header[j] if j < len(header) else ""
                if col in REPCOLS and ident in rep_exp:
                    want, got = rep_exp[ident][col], BOLD_RE.findall(c)
                    if got != ([want] if want else []):
                        F.append(("LABEL", f"{ident}: the column '{col}' prints {got or 'no label'}, the input has {want}"))
                    continue
                if "**" not in c and "H1-F" not in c:
                    continue
                if col not in colmap:
                    if BOLD_RE.search(c):
                        F.append(("LABEL", f"a label stands in the column '{col}', which carries none: {c[:60]}"))
                    continue
                i = colmap[col]
                if i >= len(ctx.tables):
                    F.append(("LABEL", f"a label stands in the column '{col}' but there is no such table"))
                    continue
                exp = ctx.expected(i)
                rest, m = c, FAM_RE.search(c)
                if m:
                    if exp["fam"] not in c:
                        F.append(("FAMILY_LINE", f"{ident}: the family line is not '{exp['fam']}': {m.group(0)}"))
                    if m.group(3) != exp["labels"]["H1-F"]:
                        F.append(("LABEL", f"H1-F: the document prints {m.group(3)}, the input has {exp['labels']['H1-F']}"))
                    rest = c[:m.start()] + c[m.end():]
                for lab in BOLD_RE.findall(rest):
                    if exp["labels"].get(ident) != lab:
                        F.append(("LABEL", f"{ident}: the document prints {lab}, the input has {exp['labels'].get(ident)}"))
                if ident == "H1" and not m:
                    F.append(("FAMILY_LINE", "H1: the label stands without the line 'families as units: [L_F, U_F], H1-F: <label>' in its table row"))
                w = exp["words"].get(ident, "")
                if ident in READS and BOLD_RE.search(rest):
                    if w and (w not in c or "S13" not in c):
                        F.append(("FALLBACK", f"{ident}: the label of a root with plates on the fallback lacks the words '{w}' or the S13 line"))
                    if not w and re.search(r"plates? on the fallback", c):
                        F.append(("FALLBACK", f"{ident}: the words 'plates on the fallback' stand beside a root that passed"))
            continue
        header = None
        if "**" not in ln and "H1-F" not in ln:
            continue
        exp = ctx.expected(ctx.q)
        work, pairs, m = ln, [], FAM_RE.search(ln)
        if m:
            pairs.append(("H1-F", m.group(3)))
            if exp["fam"] not in ln:
                F.append(("FAMILY_LINE", f"the family line is not '{exp['fam']}': {m.group(0)}"))
            work = ln[:m.start()] + " " * (m.end() - m.start()) + ln[m.end():]
        for pm in PAIR_RE.finditer(work):
            pairs.append((pm.group(1), pm.group(2)))
        masked = PAIR_RE.sub(" ", work)
        for lab in BOLD_RE.findall(masked):
            F.append(("LABEL", f"a label without the id of its hypothesis before it: {lab}: {ln[:70]}"))
        for sub, lab in pairs:
            if exp["labels"].get(sub) != lab:
                F.append(("LABEL", f"{sub}: the document prints {lab}, the input has {exp['labels'].get(sub)}"))
            if sub == "H1" and not FAM_RE.search(ln):
                F.append(("FAMILY_LINE", f"H1: the label stands without the line 'families as units: [L_F, U_F], H1-F: <label>' in the same sentence: {ln[:70]}"))
            w = exp["words"].get(sub, "")
            if sub in READS and w and w not in ln:
                F.append(("FALLBACK", f"{sub}: the label of a root with plates on the fallback lacks the words '{w}'"))
    # bare label words outside the grammar
    scan = strip(re.sub(r"\*\*[^*]*\*\*", " ", tok))
    for m in BARE_RE.finditer(scan):
        F.append(("LABEL", f"a label word outside bold and outside a quotation: {m.group(0)}"))
    # NUMBER: every number of the document is in an input
    ints, dec = number_pool(ctx.inp.all_json())
    num_text = SECTION_RE.sub(" ", ZERO_RE.sub(" ", re.sub(r"FROZEN-\d|CONFIRM-\d", "X", strip(tok))))
    num_text = re.sub(r"\b[0-9a-f]{40,64}\b", " ", num_text)
    for m in NUM_RE.finditer(num_text):
        s = m.group()
        ok = (float(s) in dec[len(s.split(".")[1])]) if "." in s else (int(s) in ints)
        if not ok:
            F.append(("NUMBER", f"the number {s} is in no input"))
    # POOLED, OTHER_FOODS, FINAL_SYSTEM on what is not quoted
    plain = strip(tok)
    for h in hits(POOLED, plain):
        F.append(("POOLED", f"a pooled sentence: {h}"))
    for h in hits(OTHER_FOODS, plain):
        F.append(("OTHER_FOODS", f"a sentence that claims or suggests that the result holds for other foods: {h}"))
    allowed = {"FROZEN-2": {"FROZEN-2", "T2(C1)"}, "FROZEN-1": {"FROZEN-1", "R0"}, "chain with C1": {"chain with C1", "C1"}, "chain with C2": {"chain with C2", "C2"}, "not decided": set()}[ctx.final["ships"]]
    for sent in re.split(r"(?<=[.;])\s+|\n", plain):
        if SHIP_WORD_RE.search(sent) and not NEGATED_SHIP_RE.search(sent):
            for m in CONFIG_RE.finditer(sent):
                if m.group(0) not in allowed:
                    F.append(("FINAL_SYSTEM", f"a configuration is named as shipped or as the final system that is not the row of the ship table: {m.group(0)} in '{sent[:80]}'"))
            if ctx.final["ships"] == "not decided":
                F.append(("FINAL_SYSTEM", f"a sentence says that something ships although the result is not decided: '{sent[:80]}'"))
    # REQUIRED sentences and the table the document quotes
    F += required(text, ctx)
    if regen:
        want = render(ctx)
        if want != text:
            a, b = want.split("\n"), text.split("\n")
            k = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
            F.append(("REGEN", f"the document differs from the one regenerated from the inputs at line {k + 1}: expected {a[k][:80] if k < len(a) else '(end)'} / found {b[k][:80] if k < len(b) else '(end)'}"))
    return F


def _strip_fixed(s: str, fixed: list) -> str:
    for x in fixed:
        s = s.replace(x, " ")
    return s


def required(text: str, ctx: Ctx) -> list:
    spec, t, F = ctx.spec, ctx.t, []
    f = h1_facts(t)
    need = [("the first line of a sample", text.split("\n")[0].startswith("SAMPLE on made-up rows")) if ctx.sample else None]
    pa, pb = pair_sentence(spec, f), None
    for tpl in (spec.pair_a, spec.pair_b):
        s = tpl.replace("[L, U]", f"[{f2(f['lo'])}, {f2(f['hi'])}]").replace("[L_F, U_F]", f"[{f2(f['LF'])}, {f2(f['UF'])}]") if f["LF"] is not None and fin(f["lo"]) else None
        if s:
            need.append((f"the pair sentence of 7.1b: {s[:50]}", (s in text) == (s == pa)))
    if agree_sentence(f):
        need.append(("the sentence on whether the two intervals disagree about 0", agree_sentence(f) in text))
        need.append(("the rule of 7.1b for the disagreement, quoted", f"> {spec.disagree_rule}" in text))
        need.append(("the rule of 7.1b for a label without a pair sentence, quoted", (f"> {spec.pair_none}" in text) == (not pa)))
    else:
        need.append(("no sentence of 7.1b with H1 NOT TESTED, and the rule quoted", "The two intervals " not in text and f"> {spec.fam_nt}" in text))
    need.append(("the sentence of 7.1 for a small change", (spec.small in text) == bool(f["small"])))
    if fb_words(t, READS["H1-F"]) and f["lab"] != "NOT TESTED":
        need.append(("S13 beside H1-F", "S13 of H1-F" in text))
    if ctx.final["row"] != 4 and fb_words(t, ship_reads(ctx.final["arm"])):
        need.append(("S13 beside the ship decision", "S13 of the ship decision" in text))
    if (t["ship"].get("three_captures") or {}).get("test") == "HA5" and fb_words(t, READS["HA5"]):
        need.append(("S13 beside D6t and the three-captures recommendation", "S13 of D6t" in text and "S13 of the recommendation" in text))
    need.append(("the sentence of 7.5", text.count(spec.s75) >= 4))
    need.append(("the quotation of 7.5", f"> {spec.sec75}" in text))
    fin_ = ctx.final
    plain = "\n".join(x for x in text.split("\n") if not x.startswith(">"))
    if fin_["row"] == 4:
        need.append(("the words not decided", '"not decided"' in plain and spec.row4 in plain))
        need.append(("no sentence that something ships", " ships for the foods of this study" not in plain))
    else:
        need.append(("'ships for the foods of this study' with the sentence that no statement about other foods rests on this run", f"{ship_name(fin_['ships'])} ships for the foods of this study" in plain and plain.count(spec.no_other_foods) >= 2))
        need.append(("the definition of 'ships'", f"> {spec.ships_def}" in text))
    if ctx.rows[0] in (2, 3):
        need.append(("the reason for the blocked ship", "FROZEN-2 does not ship. It is blocked by: " in text))
    else:
        need.append(("no blocked-ship reason", "does not ship. It is blocked by" not in text))
    need.append(("the sentence on the calories", spec.calories in text))
    need.append(("S17 and S18 as what-if tables with no ship status", "S17 and S18 are what-if tables; they give no ship status." in text and f"> {spec.s17s18}" in text))
    need.append(("the ship table of 7.4", all(f"> {x}" in text for x in spec.ship_table)))
    need.append(("the limits of section 9, quoted", all(f"> {x}" in text for x in spec.limits)))
    need.append(("the threats of section 10, quoted", all(f"> {x}" in text for x in spec.threats)))
    need.append(("the sentence on the label of record at seed 0", spec.record_seed0 in text))
    if t.get("replication"):
        need.append(("the rule of 7.2 for the replication words, quoted", f"> {spec.rep_rule}" in text and f"> {spec.r6_rule}" in text))
    need.append(("the Holm thresholds beside the labels", all(f4(t["hypotheses"][k]["holm_threshold"]) in text for k in ("HA1", "HA2", "HA3", "HA4", "HA5") if "holm_threshold" in t["hypotheses"][k])))
    for k, r in (t.get("stage1") or {}).items():
        if r["status"] == "FALLBACK":
            need.append((f"the words 'with {plates_on_fallback(r['plates_failing'])}' for root {k}", f"with {plates_on_fallback(r['plates_failing'])}" in text))
    if ctx.bug:
        m = re.search(r"^Quoted table: (first printed table|corrected table)\.", text, re.M)
        want = "first printed table" if ctx.q == 0 else "corrected table"
        need.append((f"the quoted table is the {want} (the rule of 3.7)", bool(m) and m.group(1) == want))
        need.append(("both tables side by side", "| id | first printed table | corrected table |" in text))
        need.append(("the rule of 3.7", f"> {spec.rule37}" in text))
    for x in need:
        if x and not x[1]:
            F.append(("REQUIRED", f"missing or wrong: {x[0]}"))
    # the sentence of 7.5 stands in every section that prints a label
    for chunk in re.split(r"\n(?=## )", text):
        if chunk.startswith("## ") and BOLD_RE.search("\n".join(x for x in chunk.split("\n") if not x.startswith(">"))) and spec.s75 not in chunk:
            F.append(("REQUIRED", f"a section that prints labels lacks the sentence of 7.5: {chunk.split(chr(10))[0][:60]}"))
    return F


# ------------------------------------------------------------------------------------------------------------------------------ command line
def build_ctx(a) -> Ctx:
    spec = Spec(a.prereg, a.prereg_sha256)
    inp = Inputs(a.arms, a.compare, a.first, a.arms_md, a.recompute, a.deviations, a.corrected_arms, a.corrected_arms_md, a.bug_declaration)
    return Ctx(spec, inp, sample=getattr(a, "sample", False) or (getattr(a, "doc", None) and Path(a.doc).read_text().startswith("SAMPLE on made-up rows")))


def write(ctx: Ctx, out) -> str:
    if Path(out).exists():
        raise Refused(f"{out} exists: the generator never overwrites")
    text = render(ctx)
    F = audit(text, ctx, regen=False)
    if F:
        raise Refused("the document would break its own audits: " + " | ".join(f"{c}: {m}" for c, m in F[:6]))
    with open(out, "x", encoding="utf-8") as fh:
        fh.write(text)
    return text


EPILOG = """Formats of the files that are not the arm scorer's own (they enter the document word for word, and every number in them must be a number that an input holds):
  --deviations FILE.json     a JSON list; each entry is a string, or an object {"id": "...", "what": "...", "reason": "..."} ("id" optional). Each entry is printed in section 7
                             with its reason; label words in the text are printed in lower case; a sentence that pools labels or speaks of other foods is refused.
  --bug-declaration FILE.json  a JSON object {"declared_by": "...", "where": "...", "what": "..."}: who declared the scorer bug (the independent recomputation of 8.2 item 6,
                             or the parallel session in COORDINATION.md), where (the comparison report row, or the entry of COORDINATION.md) and what the bug is (the row and the
                             definition). It is needed exactly when --corrected-arms is given (section 3.7); the two tables are then printed side by side and the table that the
                             rule of 3.7 names is quoted.
  --first ROOT=PATH          the first scorer's summary.json of a root (chain arms of section 3.6); it is read, hashed, its absolute estimates are printed, and its median error
                             is cross-checked against the arm scorer's copy.
S13 is read from the `s13` record of each label, flag and ship decision of the arm scorer's table (a dict root -> record, and `all` for several roots together); where there is
none: "S13: not in the inputs". The text file is the pre-registration (version 6, sha256 cb2e3fc09b1e24c427d56362487d00208d6265af64271eeb66b7dd6aab86c141; at the sealed commit
docs/CONFIRM2_PREREG.md and its hash): pass both as arguments.
Exit codes: 0 ok, 1 findings (check), 2 refused."""


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("write", "check"):
        p = sub.add_parser(name, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
        p.add_argument("--arms", required=True)
        p.add_argument("--arms-md")
        p.add_argument("--first", action="append", default=[], metavar="ROOT=PATH")
        p.add_argument("--compare", required=True)
        p.add_argument("--recompute")
        p.add_argument("--deviations")
        p.add_argument("--corrected-arms")
        p.add_argument("--corrected-arms-md")
        p.add_argument("--bug-declaration")
        p.add_argument("--prereg", required=True)
        p.add_argument("--prereg-sha256", required=True)
    sub.choices["write"].add_argument("--out", required=True)
    sub.choices["write"].add_argument("--sample", action="store_true")
    sub.choices["check"].add_argument("--doc", required=True)
    return ap


def main(argv=None) -> int:
    a = parser().parse_args(argv)
    try:
        ctx = build_ctx(a)
        if a.cmd == "write":
            write(ctx, a.out)
            print(f"wrote {a.out}")
            return 0
        F = audit(Path(a.doc).read_text(encoding="utf-8"), ctx, regen=True)
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    for c, m in F:
        print(f"{c}: {m}")
    print("check: " + (f"{len(F)} findings" if F else "no finding"))
    return 1 if F else 0


if __name__ == "__main__":
    sys.exit(main())
