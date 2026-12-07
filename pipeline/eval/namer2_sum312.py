"""namer2_sum312: the float sum() of CPython 3.12 for older interpreters (docs/NAMER2.md amendment A4; track MAIN/namer2).  Standard library only.

WHY.  `foodscan.kcal_fallback` weights the ingredients of a cached LLM breakdown with the builtin `sum()`.  From CPython 3.12 on, `sum()` of floats is compensated (Neumaier's improved Kahan-Babuska
summation, `builtin_sum_impl` in Python/bltinmodule.c); CPython 3.10 adds plainly from left to right.  The pipeline of record (the cluster's collector and fallback job) runs 3.12, this machine 3.10:
the matched share of the cached answer for `macaron` is 0.3 + 0.3 + 0.1 + 0.1, which is 0.8 under 3.12 (meets `MIN_MATCHED` = 0.8) and 0.7999999999999999 under 3.10 (misses it by one unit in the last place).
`namer2_price.setup_pricing()` gives `foodscan.kcal_fallback` a module-level `sum` = `sum312` when the interpreter is older than 3.12 (nothing under pipeline/foodscan/ is edited).

WHAT IT REPRODUCES (the structure of CPython 3.12's `builtin_sum_impl`, in this order):
  1. `iterable` is iterated first (a non-iterable is a TypeError before `start` is looked at); a `start` that is a str, bytes or bytearray is a TypeError with the builtin's messages.
  2. EXACT INT PHASE.  If `start` is exactly an int that fits a C long (64 bit), items that are exactly int or bool and keep the running total inside the C long range are added exactly.  The first other item
     (a float, a huge int, any object) or an addition that would leave the C long range ends the phase: result = int total + item (`PyNumber_Add`).  If the items end first the int total is returned.
  3. COMPENSATED FLOAT PHASE.  If the result is now exactly a float (the start was a float, or the item that ended phase 2 made it one): `f` = the running sum, `c` = 0.0 the compensation.  An item that is
     exactly a float: `t = f + x; c += (f - t) + x if |f| >= |x| else (x - t) + f; f = t`.  An item that is an int (bool and subclasses included) that fits a C long: `f += float(item)` (plain, as in C).  The
     first other item adds the compensation first (`if c and finite(c): f += c`) and ends the phase: result = f + item.  At the end of the items the compensation is added once, only when it is non-zero
     and finite (so a negative zero keeps its sign and an infinite or overflowed sum is not turned into a NaN), and the float `f` is returned.
  4. GENERIC PHASE.  Every remaining item: `result = result + item`.
Generators, an empty iterable, `start` as a keyword, int and bool items, mixed int and float items and other number types behave as the builtin of 3.12 does (checked against the real interpreter by
`pipeline/eval/namer2_a4_evidence.py shim` on 100 000 random lists and on every list that the pricing of the merged cache passes to sum, and by `pipeline/tests/test_namer2_price.py`).

    python3.12 -I pipeline/eval/namer2_sum312.py lists N SEED     (prints one header line and, per random list, "builtin<TAB>shim<TAB>plain" as hex of the three sums; used by the evidence tool)
    python3.12 -I pipeline/eval/namer2_sum312.py cases            (prints, per edge case of `edge_cases()`, "label<TAB>builtin<TAB>shim" as exact text: the reference table of tests/test_namer2_price.py)
    python3.12 -I pipeline/eval/namer2_sum312.py typed < FILE     (FILE: one JSON list of tokens per line, a token = "f:<float.hex>" or "i:<digits>"; prints "builtin<TAB>shim<TAB>plain" per line: the lists that the
                                                                   pricing of a cache passes to sum, recorded by the evidence tool)
"""
from __future__ import annotations

import hashlib
import math
import random
import sys

_LONG_MIN, _LONG_MAX = -(1 << 63), (1 << 63) - 1          # the C long of the 64 bit builds the evidence runs on (CPython: PyLong_AsLongAndOverflow)


def _fits_long(n: int) -> bool:
    return _LONG_MIN <= n <= _LONG_MAX


def sum312(iterable, /, start=0):
    """`sum(iterable, start)` as CPython 3.12 computes it (see the module docstring); pure Python, the same result on every interpreter that has IEEE 754 doubles."""
    it = iter(iterable)
    result = start
    if isinstance(result, str):
        raise TypeError("sum() can't sum strings [use ''.join(seq) instead]")
    if isinstance(result, bytes):
        raise TypeError("sum() can't sum bytes [use b''.join(seq) instead]")
    if isinstance(result, bytearray):
        raise TypeError("sum() can't sum bytearray [use b''.join(seq) instead]")
    if type(result) is int and _fits_long(result):                       # 2. exact int phase
        i_result = result
        for item in it:
            if type(item) is int or type(item) is bool:
                if _fits_long(item) and _fits_long(i_result + item):
                    i_result += item
                    continue
            result = i_result + item                                      # PyNumber_Add(PyLong(i_result), item)
            break
        else:
            return i_result
    if type(result) is float:                                             # 3. compensated float phase
        f, c = result, 0.0
        for item in it:
            if type(item) is float:
                t = f + item
                if abs(f) >= abs(item):
                    c += (f - t) + item
                else:
                    c += (item - t) + f
                f = t
                continue
            if isinstance(item, int):
                value = int.__index__(item)                               # the raw value, as PyLong_AsLongAndOverflow reads it (bool and subclasses too)
                if _fits_long(value):
                    f += float(value)
                    continue
            if c and math.isfinite(c):
                f += c
            result = f + item                                             # PyNumber_Add(PyFloat(f), item)
            break
        else:
            if c and math.isfinite(c):
                f += c
            return f
    for item in it:                                                       # 4. generic phase
        result = result + item
    return result


def install(module, version=None, enabled: bool = True) -> bool:
    """Give `module` the module-level name `sum` = sum312 when the interpreter (`version`, default sys.version_info) is older than 3.12; a no-op from 3.12 on (the builtin already is the 3.12 sum) and
    when `enabled` is false (the evidence tool's 'without the shim' passes remove a shim that is installed).  Installing twice is harmless.  True when `module.sum` is the shim afterwards."""
    old = tuple(sys.version_info[:3]) if version is None else tuple(version)
    if not enabled:
        if getattr(module, "sum", None) is sum312:
            del module.sum
        return False
    if old >= (3, 12):
        return False
    module.sum = sum312
    return True


# ------------------------------------------------------------------------------------------------------------------------------ the random lists of the evidence (amendment A4 (i))
def random_lists(n: int, seed: int):
    """`n` float lists of 0 to 50 items, deterministic in (n, seed) and the same on every CPython (only `Random.random()` is used, whose stream is stable across versions): six styles (shares in the unit
    interval; tenths, as the shares of a breakdown; signed values of one magnitude 1e-6 .. 1e6 per list; signed values of mixed magnitudes 1e-8 .. 1e8; products of a tenth and a kcal value; small values among
    a few of magnitude 1e16 of both signs) and, in one list of four, 1 to 3 cancelling pairs (v, -v) inserted at random places.  Yields the lists."""
    r = random.Random(seed).random
    for _ in range(n):
        pairs = (1 + int(r() * 3)) if r() < 0.25 else 0
        size = int(r() * (51 - 2 * pairs))
        style = int(r() * 6)
        scale = 10.0 ** (int(r() * 13) - 6)
        out = []
        for _ in range(size):
            u = r()
            if style == 0:
                x = u
            elif style == 1:
                x = round(u, 1)
            elif style == 2:
                x = (u - 0.5) * 2.0 * scale
            elif style == 3:
                x = (u - 0.5) * 2.0 * 10.0 ** (int(r() * 17) - 8)
            elif style == 4:
                x = round(u, 1) * (r() * 900.0)
            else:
                x = (1.0e16 if r() < 0.5 else -1.0e16) if r() < 0.06 else u
            out.append(x)
        for _ in range(pairs):
            v = (r() - 0.5) * 2.0 * 10.0 ** (int(r() * 17) - 8)
            out.insert(int(r() * (len(out) + 1)), v)
            out.insert(int(r() * (len(out) + 1)), -v)
        yield out


def enc(v) -> str:
    """Exact text of a sum: float.hex of a float, the decimal digits of an int, repr of anything else (a bool or an int subclass keeps its type name)."""
    if type(v) is float:
        return "f:" + float.hex(v)
    if type(v) is int:
        return "i:" + str(v)
    return type(v).__name__ + ":" + repr(v)


def plain_sum(values) -> float | int:
    """The sum of CPython 3.10 and older: plain left-to-right addition from the int 0 (what the builtin does there, in pure Python, so that it can be computed under 3.12 too)."""
    total = 0
    for x in values:
        total = total + x
    return total


def lists_digest(n: int, seed: int) -> str:
    """sha256 of the text of the n random lists (float.hex of every item): equal digests = the same lists in two interpreters."""
    h = hashlib.sha256()
    for lst in random_lists(n, seed):
        h.update((",".join(float.hex(x) for x in lst) + "\n").encode())
    return h.hexdigest()


def edge_cases():
    """[(label, items, kwargs)], fresh objects on every call (a generator can be used once): the inputs on which the structure of CPython 3.12's sum() shows (empty input, ints and bools, the shares of
    `macaron`, a list where the compensated and the plain sum differ, a start argument, signed zeros, infinities and NaN, an int that leaves the C long and floats after it, ints inside the float phase,
    other number types, a list concatenation).  The reference table of tests/test_namer2_price.py is the builtin's answer to these under CPython 3.12 (`cases` command)."""
    from decimal import Decimal
    from fractions import Fraction

    class MyInt(int):
        pass

    class MyFloat(float):
        pass

    inf, nan = math.inf, math.nan
    return [
        ("empty", [], {}),
        ("ints", [1, 2, 3], {}),
        ("bools", [True, True, False], {}),
        ("ten tenths", [0.1] * 10, {}),
        ("macaron shares", [0.3, 0.3, 0.1, 0.1], {}),
        ("cancelling pair", [1e16, 1.0, -1e16], {}),
        ("cancelling pair inside", [0.1, 1e16, 0.2, -1e16, 0.3], {}),
        ("start float, ints", [1, 2, 3], {"start": 0.5}),
        ("start int", [0.25, 0.5], {"start": 3}),
        ("start negative zero, empty", [], {"start": -0.0}),
        ("single negative zero", [-0.0], {}),
        ("negative zero, start negative zero", [-0.0], {"start": -0.0}),
        ("overflow to infinity", [1e308, 1e308, -1e308], {}),
        ("infinity and one", [inf, 1.0], {}),
        ("nan", [nan, 1.0], {}),
        ("infinity minus infinity", [inf, -inf], {}),
        ("int then floats", [1, 2.5, 3.5], {}),
        ("ints and floats mixed", [1, 0.1, 2, 0.2, 3, 0.3], {}),
        ("int beyond the C long, then 2048 ones", [2 ** 63] + [1.0] * 2048, {}),
        ("float 2**63, then 2048 ones", [float(2 ** 63)] + [1.0] * 2048, {}),
        ("running int total leaves the C long", [1, 2 ** 62, 2 ** 62, 2 ** 62, 2 ** 62] + [1.0] * 2048, {}),
        ("float, int beyond the C long, float", [0.1, 2 ** 70, 0.2], {}),
        ("start beyond the C long, floats", [0.1, 0.2, 0.3], {"start": 2 ** 70}),
        ("bool in the float phase", [0.5, True, 2.5], {}),
        ("int subclass in the float phase", [0.5, MyInt(3), 2.5], {}),
        ("float subclass after floats", [0.1, 0.2, MyFloat(0.3), 0.4], {}),
        ("floats and a Fraction", [0.1, Fraction(1, 3), 0.2], {}),
        ("Fractions", [Fraction(1, 3), Fraction(1, 6)], {}),
        ("floats then a complex", [0.1, 0.2, 1j], {}),
        ("Decimal and int", [Decimal("0.1"), 1], {}),
        ("list concatenation", [[1], [2, 3]], {"start": []}),
    ]


def run_cases(out) -> None:
    """`label<TAB>builtin<TAB>shim` for every edge case (exact text of the result, `EXC:<type>` for an exception) and, with the items passed as a generator, the same under the label + ' (generator)'."""
    def one(fn, items, kw):
        try:
            return enc(fn(items, **kw))
        except Exception as e:                           # noqa: BLE001  (the exception type is part of the behaviour compared)
            return "EXC:" + type(e).__name__

    cases = edge_cases()
    for label, items, kw in cases:
        out.write(f"{label}\t{one(sum, items, kw)}\t{one(sum312, items, kw)}\n")
    for label, items, kw in cases:
        out.write(f"{label} (generator)\t{one(sum, (x for x in items), kw)}\t{one(sum312, (x for x in items), kw)}\n")


def tok(v) -> str:
    """Token of one number for a typed list: "f:<float.hex>" for a float, "i:<digits>" for an int (a bool is refused: it would be read back as an int)."""
    if type(v) is float:
        return "f:" + float.hex(v)
    if type(v) is int:
        return "i:" + str(v)
    raise TypeError(f"token of {type(v).__name__} not defined")


def untok(t: str):
    kind, _, body = t.partition(":")
    if kind == "f":
        return float.fromhex(body)
    if kind == "i":
        return int(body)
    raise ValueError(f"bad token {t!r}")


def run_typed(inp, out) -> None:
    """For every input line (a JSON list of tokens): `builtin<TAB>shim<TAB>plain` of this interpreter's sum(), sum312 and the plain sum, each through `enc`."""
    import json
    for line in inp:
        if not line.strip():
            continue
        lst = [untok(t) for t in json.loads(line)]
        out.write(f"{enc(sum(lst))}\t{enc(sum312(lst))}\t{enc(plain_sum(lst))}\n")


def run_lists(n: int, seed: int, out) -> None:
    """Header line (JSON-like dict as text) and, per random list, `builtin<TAB>shim<TAB>plain` of this interpreter's builtin sum(), sum312 and the plain left-to-right sum, each through `enc`."""
    import json
    h = hashlib.sha256()
    rows = []
    for lst in random_lists(n, seed):
        h.update((",".join(float.hex(x) for x in lst) + "\n").encode())
        rows.append((enc(sum(lst)), enc(sum312(lst)), enc(plain_sum(lst))))
    out.write(json.dumps({"python": sys.version.split()[0], "n": n, "seed": seed, "lists_sha256": h.hexdigest()}) + "\n")
    for b, s, p in rows:
        out.write(f"{b}\t{s}\t{p}\n")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "lists":
        run_lists(int(sys.argv[2]), int(sys.argv[3]), sys.stdout)
    elif len(sys.argv) == 2 and sys.argv[1] == "cases":
        run_cases(sys.stdout)
    elif len(sys.argv) == 2 and sys.argv[1] == "typed":
        run_typed(sys.stdin, sys.stdout)
    else:
        sys.exit(__doc__)
