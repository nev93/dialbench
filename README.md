# DialBench

DialBench generates six kinds of reasoning task at 11 settings. In a regression fixture, two sets of different prompts shared eight task IDs. Pairing by ID produced a p-value of 0.0078 even though none of the items matched. The [evaluator repair](https://github.com/nev93/dialbench/pull/1) pairs only identical item digests and reports no paired test when none match.

## Check the benchmark

Python 3.11 or newer. These checks run without a model or API key:

```sh
python -m pip install -e .
dialbench verify --per-cell 10
dialbench difficulty --per-cell 10
```

The first command after installation regenerates 660 development items and checks every answer twice. One solver reads the structured instance; the other reads the exact prompt the model sees and uses a different algorithm. A rendered prompt that changes the answer fails this check.

The second command checks whether the dial changes the work a reference solver has to do. For example, in the recorded development check, the median number of Dijkstra relaxations rose from **8** at d = 0 to **130** at d = 1. All six families showed a positive association between the dial and their own effort measure. This is a check on the generator, not evidence that any particular model's accuracy falls as the dial rises. [Recorded effort table and solver details](docs/DIAL.md).

## What changes across settings

| Task | Instance features the generator varies |
| --- | --- |
| Arithmetic | Number of operations and size of the operands |
| Shortest route | Number of towns, added roads, and road lengths |
| Logic grid | Number of houses and attributes |
| Program tracing | Statements, loops, nesting, and registers |
| Counting under precedence constraints | Number of tasks and ordering constraints |
| String editing | Starting length and number of edits |

For integer features, the generator uses stochastic rounding, so a small change in the dial changes the expected setting. The same d need not be equally hard in two families, and a larger d does not guarantee a harder individual instance.

## Run a model

```sh
python -m pip install -e ".[analysis]"
dialbench generate --out data/dev.jsonl
dialbench run --backend ollama --model llama3.2:3b --out results/local/dev_llama.jsonl
dialbench analyze results/local/*.jsonl --out-dir results
```

Start Ollama with the selected model installed. For an OpenAI-compatible endpoint, use `--backend openai --base-url ... --api-key-env ...`. The local study evaluates single-turn answers without tools or a system prompt. This is separate from the [ADOS tool-use experiments](https://github.com/nev93/ados-benchmark).

## What is available

- **Development:** generator, answer checks, and the [recorded difficulty audit](docs/DIAL.md).
- **Evaluator fix in review:** In a regression test, the old evaluator treated eight different prompts as paired observations because they shared the same task coordinates. It reported a paired p-value of 0.0078. The [patch and test](https://github.com/nev93/dialbench/pull/1) require exact item hashes to match before computing a paired result.
- **Model study:** [preregistered protocol](PREREG.md), [amendment](PREREG-AMENDMENT-1.md), and [corrections](CORRECTIONS.md). Model-study results are not published here yet.
- **Held-out:** [seed commitment](COMMITMENT.txt) and [OpenTimestamps proof file](COMMITMENT.txt.ots). The seed is withheld for later release. The commitment records a promise about the seed; it does not establish that a model has never seen this kind of task.
- **Kaggle:** a [runner](kaggle/) is included; this is not a published Kaggle result.

The analysis reports where the fitted accuracy curve crosses 50% (d50), with bootstrap intervals. A single d50 can hide differences between families. Read the per-family curves and uncertainty alongside it. These synthetic tasks do not measure tool use, multi-turn recovery, or performance on real projects.

I designed the task families, the difficulty settings, the two-solver checks, and the study protocol. I used AI coding agents to implement them.

MIT licence. [Citation](CITATION.cff).
