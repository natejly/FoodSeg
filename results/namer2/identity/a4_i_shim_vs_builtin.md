# Amendment A4 (i): the shim against the builtin sum() of a real CPython 3.12

Made by `pipeline/eval/namer2_a4_evidence.py shim` (here CPython 3.10.12; reference CPython 3.12.16).  Overall: **PASS**.  Files (sha256, first 16 hex): tool c2abe5d325f33442, `namer2_sum312.py` a1c802df1ebd038e, `namer2_price.py` 44d5415cbade9c8e.

## Random float lists

* 100000 lists (seed 20261206; 0 to 50 items, mean 25.56; 1451 empty; 54692 with both signs; 38710 with a ratio of largest to smallest magnitude above 1e6); lists sha256 `340d1d44bcff8fcfc3b7c81aaa992b27bd014436065938a41b8d143093e25006`; the same lists in both interpreters: True
* the shim run by CPython 3.10.12 differs from the 3.12 builtin on **0** lists; the shim run by CPython 3.12 itself differs on **0**
* the test discriminates: the builtin sum() of CPython 3.10.12 differs from the 3.12 builtin on 62499 of the lists, the plain left-to-right sum on 62499
* sha256 of the 3.12 builtin sums (one line per list, exact text): `db3552e36538c9a61bfa3d0de6454a4b68f62c101135abcbad5a1db9bdc9d648`


## Every list that the pricing of the merged cache passes to sum

* cache `/home/nate/data/foodseg_main/namer2/caches/kcal_cache_all.json` (77 entries, sha256 a8d9e8c52e1ea438); matching level L1b; every raw answer through `kcal_fallback._assess` ({'unmatched': 31, 'ok': 45, 'sum': 1}); 333 calls of sum, item types {'float': 714}
* the shim differs from the 3.12 builtin on **0** of the 333 recorded lists (the shim run by CPython 3.10.12 and by 3.12)
* the plain left-to-right sum (CPython 3.10's builtin) differs from the 3.12 builtin on 41 of them:

  * `Qwen/Qwen3-VL-8B-Instruct|v2|chilli`: 4 items, 3.12 builtin f:0x1.887ae147ae148p+2, plain f:0x1.887ae147ae147p+2
  * `Qwen/Qwen3-VL-8B-Instruct|v2|chilli`: 4 items, 3.12 builtin f:0x1.25c28f5c28f5dp+2, plain f:0x1.25c28f5c28f5cp+2
  * `Qwen/Qwen3-VL-8B-Instruct|v2|cork|repair`: 4 items, 3.12 builtin f:0x1.0000000000000p+0, plain f:0x1.fffffffffffffp-1
  * `Qwen/Qwen3-VL-8B-Instruct|v2|cork|repair`: 4 items, 3.12 builtin f:0x1.0000000000000p+0, plain f:0x1.fffffffffffffp-1
  * `Qwen/Qwen3-VL-8B-Instruct|v2|cork|repair`: 4 items, 3.12 builtin f:0x1.e472b020c49bap+3, plain f:0x1.e472b020c49bbp+3
  * `Qwen/Qwen3-VL-8B-Instruct|v2|cork|repair`: 4 items, 3.12 builtin f:0x1.d072b020c49bap+1, plain f:0x1.d072b020c49bbp+1
  * `Qwen/Qwen3-VL-8B-Instruct|v2|foie gras|repair`: 3 items, 3.12 builtin f:0x1.0000000000000p+0, plain f:0x1.fffffffffffffp-1
  * `Qwen/Qwen3-VL-8B-Instruct|v2|foie gras|repair`: 3 items, 3.12 builtin f:0x1.0000000000000p+0, plain f:0x1.fffffffffffffp-1
  * `Qwen/Qwen3-VL-8B-Instruct|v2|foie gras|repair`: 3 items, 3.12 builtin f:0x1.2b2f1a9fbe76cp+4, plain f:0x1.2b2f1a9fbe76dp+4
  * `Qwen/Qwen3-VL-8B-Instruct|v2|gyoza|repair`: 5 items, 3.12 builtin f:0x1.8f7ced916872bp+3, plain f:0x1.8f7ced916872cp+3
  * `Qwen/Qwen3-VL-8B-Instruct|v2|gyoza|repair`: 5 items, 3.12 builtin f:0x1.d9db22d0e5604p+3, plain f:0x1.d9db22d0e5605p+3
  * `Qwen/Qwen3-VL-8B-Instruct|v2|jackfruit|repair`: 4 items, 3.12 builtin f:0x1.0000000000000p+0, plain f:0x1.fffffffffffffp-1
  * ... and 29 more (all in the json file under `cache.lists_where_the_plain_sum_differs`)

The recorded lists (hex floats) are in the json file under `cache.recorded_lists`; any CPython 3.12 can re-sum them with the builtin.
