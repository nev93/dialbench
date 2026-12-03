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

## Running hosted models from your own machine (untested)

`kaggle-benchmarks` reaches hosted models through an OpenAI-compatible model proxy configured by
`MODEL_PROXY_URL` and `MODEL_PROXY_API_KEY`, which `pip install kaggle && kaggle benchmarks auth`
sets up after a Kaggle sign-in. With those set, the local harness may work directly:

```bash
dialbench run --backend openai --base-url "$MODEL_PROXY_URL" --api-key-env MODEL_PROXY_API_KEY \
  --model <model-name> --split dev --per-cell 2 --max-tokens 4096 --out results/kaggle/dev_<model>.jsonl
```

This path has not been tried yet; the notebook above is the supported route.
