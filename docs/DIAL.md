# The difficulty dial

Every family maps a dial value `d` in [0, 1] to structural knobs. Integer knobs use stochastic
rounding (`dialbench.core.dial_int`): the expected value is exactly `lo + d (hi - lo)`, so the
expected difficulty moves continuously with the dial rather than in steps. Each instance also
records `effort`, a structural difficulty measure taken from a reference solver, so the dial
can be checked against something other than model accuracy.

| family | what the solver must do | knobs moved by the dial | solver A (structured problem) | solver B (re-parses the prompt text) | effort |
|---|---|---|---|---|---|
| `arith` | apply 2-24 integer operations in order | steps, operand size, size before a remainder step | left fold over the op list | builds one nested expression from the text and evaluates it | digits handled across the trace |
| `graph` | shortest route in a road network | towns 4-22, extra roads, road lengths | Dijkstra (binary heap) | Floyd-Warshall over all pairs | Dijkstra edge relaxations |
| `zebra` | logic-grid puzzle, unique solution, minimal clue set | houses 2-5, attributes 2-4 | attribute-major backtracking | house-major backtracking with unary-clue filtering | solver B search nodes |
| `program` | trace a program with loops and conditionals | statements 3-16, loop counts 2-8, nesting 0-2, registers 2-4, conditionals from 0.4 | tree-walking interpreter | translates the text to Python line by line and executes it | statements executed |
| `count` | count orders of tasks under "X before Y" rules | tasks 3-9, rules | backtracking enumeration | dynamic programming over subsets | DP states (downsets) |
| `strings` | apply 1-12 edits to a string | length 4-14, number of edits | edits on a character list | edits by string slicing | edits x length |

An instance is emitted only when `solver_a(params) == solver_b(prompt) == key`. Solver B never
sees the structured problem; it reads the same text the model reads, so a rendering bug that
changes the meaning of the prompt also shows up as a mismatch.

## Does effort rise with the dial?

Measured with `dialbench difficulty --per-cell 10` on dev-seed instances not used in any run
(indices 10000-10009), 110 instances per family. Full output: [`difficulty.json`](difficulty.json).

| family | Spearman ρ (dial, effort) | median effort at d = 0.0 / 0.5 / 1.0 | top third / bottom third |
|---|---|---|---|
| arith | 0.990 | 5 / 49 / 112 | 8.6x |
| graph | 0.998 | 8 / 50 / 130 | 7.5x |
| zebra | 0.929 | 7 / 120 / 321,236 | 14,499x |
| program | 0.931 | 3 / 27 / 58 | 11.5x |
| count | 0.921 | 6 / 19 / 52 | 5.8x |
| strings | 0.998 | 4 / 63 / 168 | 13.5x |

`tests/test_difficulty.py` fails if any family's ρ drops below 0.6 or its top-third/bottom-third
ratio below 1.5. Effort measures within a family are comparable; across families they are not.

## Verification counts

`dialbench verify --per-cell 10` regenerates 660 dev instances (6 families x 11 dials x 10)
and confirms every key with both solvers. The test suite cross-checks a further sample on a
separate seed, plus hand-worked known-answer cases for each solver pair.
