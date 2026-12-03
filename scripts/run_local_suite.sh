#!/usr/bin/env bash
# Runs the pre-registered local study (PREREG.md): every model in scripts/models.tsv on the
# dev grid, then the held-out grid. Needs an Ollama server with the models created as
# db-<name> from the GGUF files listed in models.tsv (FROM ./<name>.gguf, default template).
# Held-out raw records go to $PRIVATE_DIR and only redacted copies enter the repository.
set -euo pipefail
cd "$(dirname "$0")/.."
URL=${OLLAMA_URL:-http://127.0.0.1:11435}
PRIVATE_DIR=${PRIVATE_DIR:?set PRIVATE_DIR to a directory outside the repo}
MAXTOK=${MAXTOK:-768}
THREADS=${THREADS:-3}
mkdir -p results/local "$PRIVATE_DIR"
mapfile -t MODELS < <(tail -n +2 scripts/models.tsv | cut -f1)
for m in "${MODELS[@]}"; do
  dialbench run --model "db-$m" --base-url "$URL" --split dev --per-cell 2 \
    --max-tokens "$MAXTOK" --threads "$THREADS" --out "results/local/dev_$m.jsonl"
  dialbench run --model "db-$m" --base-url "$URL" --split heldout --per-cell 1 \
    --max-tokens "$MAXTOK" --threads "$THREADS" --out "$PRIVATE_DIR/heldout_$m.jsonl"
  dialbench redact "$PRIVATE_DIR/heldout_$m.jsonl" "results/local/heldout_$m.redacted.jsonl"
done
dialbench analyze results/local/*.jsonl --out-dir results
