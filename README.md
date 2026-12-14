# DialBench

Eight answer pairs had matching IDs but came from different questions. In a regression test, DialBench still reported a **statistically significant difference**. Checking the actual questions left no valid pairs to compare. [Replay the pairing check](#replay-the-pairing-check) · [See the fix](https://github.com/nev93/dialbench/pull/1).

## Check the benchmark

DialBench generates six kinds of reasoning task at 11 settings.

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

## Replay the pairing check

After installing the analysis dependencies, run this from the repository root:

```sh
python scripts/replay_pairing.py
```

The same eight nominal IDs produce p = 0.0078125 if IDs alone are taken as evidence of pairing. The fixed evaluator reports zero pairs and no p-value when the digests differ. A positive control uses genuinely shared digests and keeps all eight pairs. These are regression fixtures, not a comparison of model accuracy.

## What is available

- **Development:** generator, answer checks, and the [recorded difficulty audit](docs/DIAL.md).
- **Evaluator fix:** The old evaluator counted eight apparent pairs and reported an exact paired p-value of 0.0078125. The [merged patch and regression test](https://github.com/nev93/dialbench/pull/1) require exact item digests to match; in this fixture there are zero valid pairs and no paired test.
- **Model study:** [preregistered protocol](PREREG.md), [amendment](PREREG-AMENDMENT-1.md), and [corrections](CORRECTIONS.md). The protocol is public; this checkout contains no model-study results. The solver-effort measurements above do not establish an accuracy curve.
- **Held-out:** [seed commitment](COMMITMENT.txt) and [OpenTimestamps proof file](COMMITMENT.txt.ots). The seed is withheld for later release. The commitment records a promise about the seed; it does not establish that a model has never seen this kind of task.
- **Kaggle:** a [runner](kaggle/) is included; this is not a published Kaggle result.

The analysis reports where the fitted accuracy curve crosses 50% (d50), with bootstrap intervals. A single d50 can hide differences between families. Read the per-family curves and uncertainty alongside it. These synthetic tasks do not measure tool use, multi-turn recovery, or performance on real projects.

I designed the task families, the difficulty settings, the two-solver checks, and the study protocol. I used AI coding agents to implement them.

MIT licence. [Citation](CITATION.cff).
