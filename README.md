# DialBench

**Reasoning tasks with a continuous difficulty dial, keys verified two ways, and a hidden
test seed committed in advance.**

Fixed benchmarks saturate and leak into training data. DialBench generates fresh instances on
demand from six task families, and a single number, the dial `d` in [0, 1], controls how hard
they are. That turns "model X scores 71%" into a curve: accuracy against difficulty, and the
dial setting where each model's accuracy falls through 50% (its *collapse point*).

- **Continuous dial.** Each family maps `d` to structural knobs (steps, graph size, houses and
  attributes, loop depth...). Stochastic rounding makes expected difficulty continuous in `d`.
  A solver-side effort measure rises with the dial in every family (Spearman ρ 0.92-1.00,
  [docs/DIAL.md](docs/DIAL.md)).
- **Keys checked two ways.** Solver A works on the structured problem. Solver B re-parses the
  prompt text a model sees and uses a different algorithm (Dijkstra vs Floyd-Warshall, backtracking
  vs subset DP, an interpreter vs translation to Python, and so on). An instance is emitted only
  when both agree with the key. 660 dev instances re-verified by `dialbench verify`.
- **Hidden seed, committed first.** Held-out items come from a secret 256-bit seed. Its SHA-256
  commitment ([`COMMITMENT.txt`](COMMITMENT.txt)) was published and submitted to OpenTimestamps
  before any held-out item was generated (Bitcoin confirmation pending as of 3 Dec 2026, 23:00 CET; see
  [`CORRECTIONS.md`](CORRECTIONS.md)). Held-out results are published with
  item digests only; the seed is revealed when the held-out study reports, so anyone can
  regenerate the items and check the scores.
- **Harness and analysis.** One command runs a model (local Ollama or any OpenAI-compatible
  endpoint) and another produces accuracy-collapse curves, collapse points with bootstrap
  intervals, and exact paired comparisons between models.

## Status (3 Dec 2026)

| | |
|---|---|
| Generator, 6 families, two-way verifiers, effort check | done, 74 tests pass, ruff clean |
| Held-out seed commitment + OpenTimestamps proof | done ([`COMMITMENT.txt`](COMMITMENT.txt), [`.ots`](COMMITMENT.txt.ots)) |
| Pre-registered local study, 8 open-weight models (1-4B) | registered in [`PREREG.md`](PREREG.md), running; results target 9 Dec |
| Kaggle-hosted models | notebook prepared in [`kaggle/`](kaggle/), not yet run or published |

Results will appear here, in [`results/RESULTS.md`](results/) and as `results/collapse_curves.png`.
Nulls, ceilings and failed expectations are reported as they come out.

## Quick start

```bash
pip install -e ".[dev]"
dialbench verify --per-cell 10                 # regenerate and cross-check 660 keys
dialbench difficulty --per-cell 10             # effort vs dial, per family
dialbench generate --out data/dev.jsonl        # public dev split (prompts + keys)
dialbench run --backend ollama --model llama3.2:3b --out results/local/dev_llama.jsonl
dialbench analyze results/local/*.jsonl --out-dir results
```

Any OpenAI-compatible endpoint works with `--backend openai --base-url ... --api-key-env ...`.

## Families

`arith` (operation chains), `graph` (shortest routes), `zebra` (logic grids with a unique
solution and a minimal clue set), `program` (tracing loops and conditionals), `count`
(counting orders under precedence rules), `strings` (state tracking through edits). Details,
knobs and solvers: [docs/DIAL.md](docs/DIAL.md).

## Relation to ados-benchmark

DialBench is the "ladder v2 generator" milestone of
[ados-benchmark](https://github.com/nev93/ados-benchmark). The first five-tier ladder there had
fixed difficulty steps and hit a ceiling on its easier tiers. DialBench replaces the steps with
a continuous dial and adds a held-out seed. Five of its families generalise ladder families;
`strings` is new. DialBench measures models only; it involves no system prompt.

## Limits

- Single-turn, no tools: this measures reasoning in one reply, not agent behaviour.
- The families are synthetic puzzles. A collapse point says how far a model's accuracy holds up
  on these structures, not how it does on real-world tasks.
- Effort is comparable within a family, not across families.
- Procedurally generated reasoning benchmarks already exist (for example SATBench and
  SCALER); DialBench's additions are the continuous dial with a checked effort measure, the
  two-way key verification against the rendered text, and the pre-committed hidden seed.

## Authorship

Michał Łacina designed DialBench: the families, the dial, the two-way verification rule, the
commit-reveal protocol, the study design and the acceptance tests. The code was written by AI
coding agents working under that design. He reviewed it and the results, and can explain the
method.

## Licence and citation

MIT. See [`CITATION.cff`](CITATION.cff).
