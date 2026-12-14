# DialBench

I found a bug that could make one model look better by pairing answers to different questions. In my regression test, eight matching IDs produced a statistically significant difference if the questions were ignored. Requiring matching question digests left no valid pairs in the fixture. The import check below recomputes those digests from the actual source files. [Replay the pairing check](#replay-the-pairing-check) · [See the fix](https://github.com/nev93/dialbench/pull/1).

[For a comparison that already has a verified match, see how I check what the scores support](https://github.com/nev93/leaderboard-significance/blob/main/MODEL-EVAL.md).

## Check two result files against their source questions

Run this locally from a checkout with Python 3.11+. Supply each run’s actual source manifest and full DialBench result file, not just exported percentages or redacted answers:

```sh
python -m dialbench audit-pairs \
  --items-a run-a-items.jsonl --results-a run-a-results.jsonl \
  --items-b run-b-items.jsonl --results-b run-b-results.jsonl
```

For development runs, save the item manifests with `python -m dialbench generate --out run-a-items.jsonl`, using the settings of the corresponding run. The audit recomputes item digests from the source question, answer key and coordinates, then re-extracts and regrades the saved responses. Copied digests, conflicting scores and duplicate result coordinates block the test. Nothing is uploaded.

The JSON report lists verified matches, exclusions and conflicts. The default tests only complete matching cohorts. Use `--allow-overlap` only if you intend to report the verified intersection rather than the full runs; it never waives a conflict. The optional test is one two-sided exact McNemar comparison, without a multiple-testing adjustment. The command exits with status 2 when no test is issued.

Choose the comparison before looking at outcomes. This audit checks consistency with the files you supply. It does not authenticate what an endpoint received, prove that scoring keys are correct, or check that model settings were otherwise comparable. Do not publish private manifests or raw outputs.

## Replay the pairing check

From the repository root, install the analysis dependencies and run the test. No model or API key is needed.

```sh
python -m pip install -e ".[analysis]"
python scripts/replay_pairing.py
```

The same eight nominal IDs produce p = 0.0078125 if IDs alone are taken as evidence of pairing. The fixed evaluator reports zero pairs and no p-value when the digests differ. A positive control uses genuinely shared digests and keeps all eight pairs. These are regression fixtures, not a comparison of model accuracy.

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

## What is available

- **Development:** generator, answer checks, and the [recorded difficulty audit](docs/DIAL.md).
- **Evaluator fix:** The old evaluator counted eight apparent pairs and reported an exact paired p-value of 0.0078125. The [merged patch and regression test](https://github.com/nev93/dialbench/pull/1) require exact item digests to match; in this fixture there are zero valid pairs and no paired test.
- **Model study:** [preregistered protocol](PREREG.md), [amendment](PREREG-AMENDMENT-1.md), and [corrections](CORRECTIONS.md). The protocol is public; this checkout contains no model-study results. The solver-effort measurements above do not establish an accuracy curve.
- **Held-out:** [seed commitment](COMMITMENT.txt) and [OpenTimestamps proof file](COMMITMENT.txt.ots). The seed is withheld for later release. The commitment records a promise about the seed; it does not establish that a model has never seen this kind of task.
- **Kaggle:** a [runner](kaggle/) is included; this is not a published Kaggle result.

The analysis reports where the fitted accuracy curve crosses 50% (d50), with bootstrap intervals. A single d50 can hide differences between families. Read the per-family curves and uncertainty alongside it. These synthetic tasks do not measure tool use, multi-turn recovery, or performance on real projects.

I designed the task families, the difficulty settings, the two-solver checks, and the study protocol. I used AI coding agents to implement them.

MIT licence. [Citation](CITATION.cff).
