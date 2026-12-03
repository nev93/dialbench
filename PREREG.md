# Pre-registration: DialBench v0.1 local multi-model study

Written 3 Dec 2026, before any model was run on the grid below. This file is hashed and
anchored with OpenTimestamps (`PREREG.md.ots`) before the runs start. Deviations are listed at
the end of `results/RESULTS.md`; this file is not edited after stamping.

## Question
How does accuracy fall as the difficulty dial rises, where does each model's accuracy cross
50% (the *collapse point*), and do the families collapse at different dial settings?

## Materials
- Generator: DialBench v0.1.0 (this repository at the stamped commit). Six families: `arith`,
  `graph`, `zebra`, `program`, `count`, `strings`. Every key is computed by solver A on the
  structured problem and re-derived by solver B from the prompt text with a different
  algorithm; an instance is only emitted when both agree with the key.
- Dev grid (public): seed `dialbench-dev-v1`, dial 0.0, 0.1, ..., 1.0, 2 instances per family
  and dial cell = 132 items per model.
- Held-out grid (sealed): the secret seed committed in `COMMITMENT.txt`, same dials,
  1 instance per cell = 66 items per model. Raw held-out outputs stay private until the seed is
  revealed; only redacted records (correct/incorrect, item digest, tokens, time) are published.
- Models: the 8 open-weight instruction-tuned models in `scripts/models.tsv` (1.0B-3.9B
  parameters, Q4_K_M GGUF, files pinned by SHA-256), served locally with Ollama on CPU with 3
  threads, run one after another from smallest to largest.
- Decoding: one user message (the prompt), no system prompt, temperature 0, seed 0, at most
  768 output tokens, context 4096, one attempt. Infrastructure errors are retried up to 3
  times; an item that still fails is reported as missing, not scored.

## Endpoints
- **Primary:** per model, the collapse point d50 on the dev grid, pooling the six families:
  the dial at which a logistic fit of item correctness on dial crosses 50%, with a 95%
  percentile-bootstrap interval (1000 resamples of items within dial cells).
- **Secondary:** (1) collapse point per model and family; (2) accuracy per model and family;
  (3) pairwise model comparisons by exact McNemar test on shared dev items, reported
  unadjusted and with a Holm correction; (4) dev vs held-out accuracy per model with Wilson
  intervals; (5) share of replies with no `ANSWER:` line and share truncated at the token cap.
- Scoring is the deterministic `dialbench.harness.score`: last `ANSWER:` line, normalised;
  numeric families accept commas and a trailing "km". A truncated or answerless reply is wrong.

## Expectations (stated before running)
- All models near ceiling at dial 0.0 and far below 50% at dial 1.0 on most families.
- Collapse points ordered roughly by model size, with wide intervals at this item count.
- `zebra` and `count` collapse earliest; `strings` and `graph` latest.
These are guesses; the report states which held and which did not.

## What this study cannot show
Small CPU-served models at temperature 0 and one sample per item: results describe these
models under this decoding, not frontier models and not best-of-n performance. 132 items per
model give a collapse-point interval of roughly ±0.1-0.2 dial units. The held-out check
only shows that the dev split is not easier than fresh items for these models; it cannot
detect contamination in models trained after this repository was published.

## Calls made before this file was stamped
Four harness smoke-test calls to `gemma-3-1b` on dev items (`arith-d0.000-i0` once,
`strings-d0.500-i0` three times while choosing the CPU thread count). They were used only to
check that the harness works and how fast it is; they are not part of any result. No other
model has seen any grid item, and no held-out item has been generated outside the test suite's
throwaway seeds.
