"""Instance generation with two-way key verification, and split construction."""

from __future__ import annotations

from collections.abc import Iterable

from .core import DEV_SEED, Instance, instance_rng
from .families import FAMILIES

#: Default evaluation grid: 11 evenly spaced dial settings.
DEFAULT_DIALS = tuple(round(i / 10, 1) for i in range(11))


class KeyMismatch(AssertionError):
    """Raised when the two independent solvers disagree with each other or with the key."""


def make_instance(master_seed: str, family: str, dial: float, index: int) -> Instance:
    mod = FAMILIES[family]
    dial = round(float(dial), 6)
    inst = mod.generate(instance_rng(master_seed, family, dial, index), dial, index)
    a = mod.solve_a(inst.params)
    b = mod.solve_b(inst.prompt)
    if not (a == b == inst.answer):
        raise KeyMismatch(f"{inst.instance_id}: key={inst.answer!r} solver_a={a!r} solver_b={b!r}")
    return inst


def build_split(
    master_seed: str = DEV_SEED,
    families: Iterable[str] | None = None,
    dials: Iterable[float] = DEFAULT_DIALS,
    per_cell: int = 4,
    start_index: int = 0,
) -> list[Instance]:
    fams = list(families) if families is not None else list(FAMILIES)
    dials = list(dials)
    return [
        make_instance(master_seed, f, d, i)
        for f in fams
        for d in dials
        for i in range(start_index, start_index + per_cell)
    ]
