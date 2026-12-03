# Kaggle Community Benchmarks package (prepared, not published)

`dialbench_kaggle.py` is a notebook in `# %%` cell format for Kaggle Community Benchmarks
(`kaggle-benchmarks` 0.6.3 API). It generates the public dev split inside the notebook and
scores answers with the same `extract_answer` / `score` functions as the local harness.

Nothing here has been uploaded. Publishing the task and its Benchmark page is done by the
account owner from Kaggle. Steps:

1. Kaggle account with phone verification (needed for hosted-model access in notebooks).
2. New notebook, Internet on, paste the cells; run with `RUN_MODE = "pilot"` and check the output.
3. `RUN_MODE = "full"` with the chosen `MODELS`, then download the JSONL files into `results/kaggle/`.
4. `RUN_MODE = "task"` and *Save Task*, then create the Benchmark page.
