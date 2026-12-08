"""Accuracy-collapse curves, collapse points and paired model comparisons.

Per model and family we fit a logistic curve in the dial,

    P(correct | d) = 1 / (1 + exp(-(a - b * d))),

by maximum likelihood (Newton/IRLS) on item-level outcomes. The *collapse point* d50 = a / b
is the dial setting at which the fitted accuracy crosses 50%. Its 95% interval comes from a
percentile bootstrap that resamples items within each dial cell. This is a one-parameter-per-
item-family item-response model in which item difficulty is the dial itself.
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np


def load(paths: list[str | Path]) -> list[dict]:
    recs: list[dict] = []
    for p in paths:
        for line in Path(p).read_text().splitlines():
            if line.strip():
                recs.append(json.loads(line))
    return recs


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, mid - half), min(1.0, mid + half))


HI, LO = 1.5, -0.5  # collapse points are clipped to [LO, HI]: "no collapse on grid" / "below grid"


def fit_logistic(d: np.ndarray, y: np.ndarray, ridge: float = 1e-3, iters: int = 100) -> tuple[float, float]:
    """MLE of (a, b) in P = sigmoid(a - b d), with a tiny ridge so separable data stay finite."""
    X = np.column_stack([np.ones_like(d), -d])
    w = np.zeros(2)
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(X @ w)))
        g = X.T @ (y - p) - ridge * w
        H = -(X.T * (p * (1 - p))) @ X - ridge * np.eye(2)
        step = np.linalg.solve(H, g)
        w = w - step
        if np.max(np.abs(step)) < 1e-10:
            break
    return float(w[0]), float(w[1])


def collapse_point(d: np.ndarray, y: np.ndarray) -> float:
    """Dial at which fitted accuracy is 50%, clipped to [-0.5, 1.5]; all-correct data give 1.5
    and all-wrong data -0.5 (reported as "no collapse on grid" / "below grid")."""
    if y.all():
        return HI
    if not y.any():
        return LO
    a, b = fit_logistic(d, y)
    if b <= 1e-9:
        return HI if a > 0 else LO
    return float(np.clip(a / b, -0.5, 1.5))


def bootstrap_collapse(d: np.ndarray, y: np.ndarray, reps: int = 1000, seed: int = 0) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    cells = defaultdict(list)
    for i, dv in enumerate(d):
        cells[float(dv)].append(i)
    groups = [np.array(v) for v in cells.values()]
    out = []
    for _ in range(reps):
        idx = np.concatenate([g[rng.integers(0, len(g), len(g))] for g in groups])
        out.append(collapse_point(d[idx], y[idx]))
    arr = np.array(out, dtype=float)
    return float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5))


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value from the discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * tail)


def holm(pvals: list[float]) -> list[float]:
    """Holm step-down adjusted p-values, in the input order."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj


def _correct(record: dict) -> bool:
    """Apply the registered scoring rule to old as well as new run records."""
    return bool(record["correct"]) and not record.get("truncated", False)


def _dev_records(recs: list[dict]) -> list[dict]:
    return [r for r in recs if r.get("split", "dev") == "dev"]


def summarise(recs: list[dict], reps: int = 1000) -> dict:
    """Primary analysis on the dev split; held-out records (if any) give a dev-vs-held-out check."""
    seen = set()
    for r in recs:
        if not r.get("digest"):
            continue
        key = (r["model"], r.get("split", "dev"), r["digest"])
        if key in seen:
            raise ValueError(f"duplicate model/split/item record: {key}")
        seen.add(key)
    held = [r for r in recs if r.get("split") == "heldout"]
    recs = _dev_records(recs)
    models = sorted({r["model"] for r in recs})
    fams = sorted({r["family"] for r in recs})
    dials = sorted({r["dial"] for r in recs})
    out: dict = {"models": models, "families": fams, "dials": dials, "per_model": {}, "pairs": []}
    for m in models:
        mr = [r for r in recs if r["model"] == m]
        entry = {
            "n": len(mr),
            "accuracy": sum(_correct(r) for r in mr) / len(mr),
            "truncated": sum(bool(r.get("truncated")) for r in mr) / len(mr),
            "no_answer": sum("predicted" in r and r["predicted"] is None for r in mr) / len(mr),
            "families": {},
        }
        all_d = np.array([r["dial"] for r in mr], dtype=float)
        all_y = np.array([_correct(r) for r in mr], dtype=float)
        entry["collapse"] = collapse_point(all_d, all_y)
        entry["collapse_ci"] = bootstrap_collapse(all_d, all_y, reps)
        for f in fams:
            fr = [r for r in mr if r["family"] == f]
            if not fr:
                continue
            d = np.array([r["dial"] for r in fr], dtype=float)
            y = np.array([_correct(r) for r in fr], dtype=float)
            curve = {}
            for dv in dials:
                cell = [_correct(r) for r in fr if r["dial"] == dv]
                if cell:
                    curve[str(dv)] = [sum(cell), len(cell)]
            entry["families"][f] = {
                "accuracy": float(y.mean()),
                "curve": curve,
                "collapse": collapse_point(d, y),
                "collapse_ci": bootstrap_collapse(d, y, reps),
            }
        out["per_model"][m] = entry
    # An instance ID is a coordinate, not an identity across dataset seeds.
    by = {m: {r["digest"]: _correct(r) for r in recs if r["model"] == m and r.get("digest")} for m in models}
    out["unpaired_records_without_digest"] = sum(not r.get("digest") for r in recs)
    for m1, m2 in combinations(models, 2):
        shared = sorted(set(by[m1]) & set(by[m2]))
        b = sum(by[m1][i] and not by[m2][i] for i in shared)
        c = sum(by[m2][i] and not by[m1][i] for i in shared)
        out["pairs"].append(
            {
                "a": m1,
                "b": m2,
                "n": len(shared),
                "a_only": b,
                "b_only": c,
                "p": mcnemar_exact(b, c) if shared else None,
                "p_holm": None,
            }
        )
    tested = [pair for pair in out["pairs"] if pair["n"]]
    for p_adj, pair in zip(holm([p["p"] for p in tested]), tested, strict=True):
        pair["p_holm"] = p_adj
    out["heldout_check"] = {}
    for m in models:
        hr = [r for r in held if r["model"] == m]
        if not hr:
            continue
        hk = sum(_correct(r) for r in hr)
        dr = [r for r in recs if r["model"] == m]
        dk = sum(_correct(r) for r in dr)
        out["heldout_check"][m] = {
            "dev": [dk, len(dr), *wilson(dk, len(dr))],
            "heldout": [hk, len(hr), *wilson(hk, len(hr))],
        }
    return out


def fmt_collapse(x: float) -> str:
    if x >= HI:
        return "> 1.0 (no collapse on grid)"
    if x <= LO:
        return "< 0.0 (below grid)"
    if x > 1.0:
        return f"{x:.2f} (extrapolated)"
    if x < 0.0:
        return f"{x:.2f} (extrapolated)"
    return f"{x:.2f}"


def plot(recs: list[dict], out_png: str | Path) -> None:
    """Plot the dev split to match the primary analysis in the report."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    recs = _dev_records(recs)
    models = sorted({r["model"] for r in recs})
    fams = sorted({r["family"] for r in recs})
    dials = sorted({r["dial"] for r in recs})
    ncol = 3 if len(fams) > 4 else 2
    nrow = math.ceil((len(fams) + 1) / ncol)
    fig, axes = plt.subplots(nrow, ncol, figsize=(5 * ncol, 3.6 * nrow), squeeze=False)
    panels = [("all families", None)] + [(f, f) for f in fams]
    for ax, (title, fam) in zip(axes.flat, panels, strict=False):
        for m in models:
            ys = []
            for dv in dials:
                cell = [
                    _correct(r)
                    for r in recs
                    if r["model"] == m and r["dial"] == dv and (fam is None or r["family"] == fam)
                ]
                ys.append(sum(cell) / len(cell) if cell else np.nan)
            ax.plot(dials, ys, marker="o", ms=3, label=m.split(":", 1)[-1])
        ax.axhline(0.5, color="grey", lw=0.6, ls="--")
        ax.set_title(title)
        ax.set_ylim(-0.03, 1.03)
        ax.set_xlabel("difficulty dial")
        ax.set_ylabel("accuracy")
    for ax in list(axes.flat)[len(panels) :]:
        ax.axis("off")
    axes.flat[0].legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    fig.savefig(out_png, dpi=130)
    plt.close(fig)
