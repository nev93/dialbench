# %% [markdown]
# # DialBench on Kaggle Community Benchmarks (prepared, not yet published)
# Runs the public DialBench **dev** split (6 task families x 11 dial settings x N instances) on
# Kaggle-hosted models and writes one record per item in the same JSONL format as the local
# harness, so `dialbench analyze` produces the same curves and collapse points.
# One user message per item, no system prompt, temperature 0, one attempt; API errors are
# retried up to 3 times, wrong answers never. The held-out seed is never used here.

# %%
# 1. CONFIG
# !pip install -q "git+https://github.com/nev93/dialbench@v0.1.0"
import json
import os
import time

import kaggle_benchmarks as kbench
import pandas as pd

from dialbench.core import DEV_SEED
from dialbench.generate import DEFAULT_DIALS, build_split
from dialbench.harness import extract_answer, score

RUN_MODE = "pilot"  # "pilot" (1 instance per cell, default model) -> "full" (MODELS) ; "task" before Save Task
PER_CELL = 3
MODELS = None  # None = every model kbench offers; or a list of names
N_JOBS = 4
API_RETRIES = 3
OUT_DIR = "/kaggle/working" if os.path.isdir("/kaggle/working") else "."

# %%
# 2. MODELS
available = list(kbench.llms.keys())
print(len(available), "models available:\n" + "\n".join(available))
if MODELS is None:
    MODELS = available

# %%
# 3. ITEMS (generated in the notebook from the public dev seed; keys verified two ways on generation)
ITEMS = {i.instance_id: i for i in build_split(DEV_SEED, None, DEFAULT_DIALS, PER_CELL)}
print(len(ITEMS), "items")


# %%
# 4. ONE ITEM
@kbench.task(name="dialbench_item", store_task=False)
def dialbench_item(llm, instance_id: str) -> dict:
    inst = ITEMS[instance_id]
    text, err, usage = "", None, None
    t0 = time.time()
    for attempt in range(1, API_RETRIES + 1):
        try:
            with kbench.chats.new(instance_id) as chat:
                text = llm.prompt(inst.prompt, temperature=0)
                usage = chat.usage
            err = None
            break
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {e}"[:300]
            time.sleep(10 * attempt)
    pred = extract_answer(text)
    return dict(
        model=f"kaggle:{getattr(llm, 'name', str(llm))}", split="dev", instance_id=instance_id,
        digest=inst.digest(), family=inst.family, dial=inst.dial, index=inst.index, effort=inst.effort,
        answer=inst.answer, predicted=pred, correct=(err is None) and score(inst.family, pred, inst.answer),
        truncated=None, prompt_tokens=getattr(usage, "input_tokens", None),
        output_tokens=getattr(usage, "output_tokens", None), seconds=round(time.time() - t0, 2),
        output=text[-6000:], error=err,
    )


# %%
# 5. MAIN TASK (what "Save Task" / "Evaluate More Models" executes, one model per run)
@kbench.task(name="dialbench", description="DialBench: accuracy vs a continuous difficulty dial on 6 procedurally generated reasoning families")
def dialbench(llm, pilot: bool = False) -> float:
    ids = [i for i in ITEMS if (not pilot or ITEMS[i].index == 0)]
    tag = "".join(c if c.isalnum() else "_" for c in getattr(llm, "name", "model")) + ("_pilot" if pilot else "")
    path = f"{OUT_DIR}/dialbench_{tag}.jsonl"
    done = set()
    if os.path.exists(path):
        done = {json.loads(x)["instance_id"] for x in open(path) if '"error": null' in x}
    todo = pd.DataFrame({"instance_id": [i for i in ids if i not in done]})
    if len(todo):
        runs = dialbench_item.evaluate(llm=[llm], evaluation_data=todo, n_jobs=N_JOBS, on_failure="continue")
        with open(path, "a") as fh:
            for r in runs.as_dataframe()["result"]:
                if isinstance(r, dict):
                    fh.write(json.dumps(r) + "\n")
    recs = [json.loads(x) for x in open(path)]
    clean = [r for r in recs if r["error"] is None]
    acc = sum(r["correct"] for r in clean) / max(1, len(clean))
    print(f"{tag}: {len(clean)} clean items, accuracy {acc:.3f}")
    return acc


# %%
# 6. RUN
if RUN_MODE == "pilot":
    dialbench.run(kbench.llm, pilot=True)
elif RUN_MODE == "full":
    for m in MODELS:
        print("=" * 20, m)
        dialbench.run(kbench.llms[m])
elif RUN_MODE == "task":
    dialbench.run(kbench.llm)

# %% [markdown]
# Download `dialbench_*.jsonl` from /kaggle/working, put them in `results/kaggle/`, then run
# `dialbench analyze results/local/*.jsonl results/kaggle/*.jsonl --out-dir results`.
