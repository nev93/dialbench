"""Task families. Each module exposes ``NAME``, ``generate(rng, dial, index)``,
``solve_a(params)`` (works on the structured problem) and ``solve_b(prompt)`` (re-parses the
rendered prompt text and uses a different algorithm)."""

from . import arith, count, graph, program, strings, zebra

FAMILIES = {m.NAME: m for m in (arith, graph, zebra, program, count, strings)}

#: Which ados-benchmark ladder family each DialBench family generalises.
LADDER_LINEAGE = {
    "arith": "word problems / number theory (exact arithmetic)",
    "graph": "planning (routes)",
    "zebra": "logic (zebra grids)",
    "program": "long-horizon (register machine)",
    "count": "scheduling / combinatorics (counting orders)",
    "strings": "new in DialBench (state tracking)",
}
