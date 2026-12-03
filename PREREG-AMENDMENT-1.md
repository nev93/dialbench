# Amendment 1 to PREREG.md (4 Dec 2026, before any result was analysed)

**Why.** The first model (llama-3.2-1b) took about 40 s per item on the shared 8-core CPU
(other jobs were running on the same machine), which would not finish the registered grid
for 8 models in time. Only 30 items of that model (15 at index 0 and 15 at index 1) had been run when this was decided.

**Change.** Dev grid: 1 instance per family and dial cell (index 0), 66 items per model,
instead of 2. Held-out grid unchanged: 1 instance per cell, 66 items per model. The index-0
items already run for llama-3.2-1b are kept; its 15 index-1 items were set aside and are not
analysed. Nothing else changes: endpoints, decoding, models and scoring are as in `PREREG.md`.

**Consequence.** 66 dev items per model give wide collapse-point intervals (roughly ±0.2-0.3
dial units). Per-family collapse points rest on 11 items each and are descriptive only. This
is stated again in `results/RESULTS.md`.

**Seen before the amendment.** All 30 llama-3.2-1b records run so far (arith dials 0.0-1.0 and
graph dials 0.0-0.3, indices 0 and 1): 4 of 30 correct, 3 truncated at the token cap. This did
not influence the choice, which was made on speed alone.
