# Roadmap

Dates are targets. An item is ticked only in the commit that adds it; a missed date gets a note,
not a silent re-date. DialBench is the "ladder v2 generator" milestone of
[ados-benchmark](https://github.com/nev93/ados-benchmark/blob/main/ROADMAP.md).

| Target | Milestone | Acceptance test |
|---|---|---|
| 6 Dec 2026 | [x] **Generator and two-way verifiers** | Six families, continuous dial, every key confirmed by two solvers (one re-parsing the prompt), effort rises with the dial (ρ > 0.6 per family), tests and ruff clean. |
| 6 Dec 2026 | [x] **Held-out seed committed** | `COMMITMENT.txt` with an OpenTimestamps proof, committed before any held-out item was generated. |
| 6 Dec 2026 | [x] **Pre-registration of the local study** | `PREREG.md` stamped before the first model call. |
| 9 Dec 2026 | [ ] **Multi-model results** | The 8 local models in `scripts/models.tsv` run on the pre-registered grid; `results/RESULTS.md`, `results/summary.json`, `results/collapse_curves.png`; raw dev records; redacted held-out records. |
| 10 Dec 2026 | [ ] **Kaggle-hosted models** | The prepared notebook in `kaggle/` run on hosted models and merged into the same analysis. Depends on Kaggle account verification by the account owner. |
| 10 Dec 2026 | [ ] **v0.1.0 tag** | Release with the results above. |
| at the held-out report | [ ] **Seed reveal** | Seed published; `dialbench reveal-check` matches `COMMITMENT.txt`; held-out raw records published. |
