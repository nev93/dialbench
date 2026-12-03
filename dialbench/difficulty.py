"""Checks that the structural difficulty measure rises with the dial."""

from __future__ import annotations

import math

from .core import DEV_SEED
from .families import FAMILIES
from .generate import DEFAULT_DIALS, make_instance


def _ranks(xs: list[float]) -> list[float]:
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def spearman(x: list[float], y: list[float]) -> float:
    rx, ry = _ranks(x), _ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    vx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    vy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return cov / (vx * vy)


def monotonicity(per_cell: int = 10, seed: str = DEV_SEED, dials=DEFAULT_DIALS) -> dict:
    """Per family: Spearman rho between dial and effort, and the median effort per dial."""
    report = {}
    for fam in FAMILIES:
        xs, ys, med = [], [], {}
        for d in dials:
            cell = [make_instance(seed, fam, d, 10_000 + i).effort for i in range(per_cell)]
            xs += [d] * len(cell)
            ys += cell
            med[d] = sorted(cell)[len(cell) // 2]
        thirds = len(dials) // 3
        lo = sum(med[d] for d in dials[:thirds]) / thirds
        hi = sum(med[d] for d in dials[-thirds:]) / thirds
        report[fam] = {
            "spearman": spearman(xs, ys),
            "median_effort": med,
            "top_over_bottom": hi / max(lo, 1e-9),
        }
    return report
