# Agreement of the blind Claude verdicts with J1 and J2

Command, run from the repository root:

    python3 -I pipeline/eval/name_judge.py agreement results/namejudge/blind_claude.tsv

Verdicts: `results/namejudge/blind_claude.tsv`, the 300 pairs of `blind_sample.tsv` (columns id, relation, confidence; the command reads id and relation). Output of the command below, unchanged.

J1 against the other verdicts: n = 300 pairs; agree five-way 79.0 %, binary 83.0 %; kappa five-way 0.728 [0.667, 0.783], binary 0.668 [0.586, 0.743] (95 % bootstrap over pairs)

five-way confusion (rows J1, columns the other verdicts):

|  | same | narrower | broader | group | different |
|---|---|---|---|---|---|
| same | 21 | 2 | 0 | 0 | 5 |
| narrower | 0 | 67 | 2 | 0 | 9 |
| broader | 0 | 4 | 34 | 6 | 30 |
| group | 0 | 0 | 0 | 38 | 4 |
| different | 0 | 0 | 1 | 0 | 77 |

binary confusion (rows J1, columns the other verdicts; ok = same, narrower or broader):

|  | ok | not |
|---|---|---|
| ok | 130 | 50 |
| not | 1 | 119 |

J2 against the other verdicts: n = 300 pairs; agree five-way 90.7 %, binary 93.3 %; kappa five-way 0.871 [0.823, 0.913], binary 0.865 [0.805, 0.918] (95 % bootstrap over pairs)

five-way confusion (rows J2, columns the other verdicts):

|  | same | narrower | broader | group | different |
|---|---|---|---|---|---|
| same | 19 | 0 | 0 | 0 | 3 |
| narrower | 0 | 72 | 1 | 0 | 0 |
| broader | 2 | 0 | 28 | 1 | 7 |
| group | 0 | 0 | 0 | 40 | 2 |
| different | 0 | 1 | 8 | 3 | 113 |

binary confusion (rows J2, columns the other verdicts; ok = same, narrower or broader):

|  | ok | not |
|---|---|---|
| ok | 122 | 11 |
| not | 9 | 158 |
