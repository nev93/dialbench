"""Shared types and deterministic seeding.

Every instance is a pure function of ``(master_seed, family, dial, index)``. The master seed
of the public ``dev`` split is a fixed string; the master seed of the ``heldout`` split is a
secret 256-bit value whose SHA-256 commitment is published (see ``dialbench.commit``).
"""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import asdict, dataclass, field
from typing import Any

DEV_SEED = "dialbench-dev-v1"
ANSWER_INSTRUCTION = (
    "Work it out, showing brief working if you need it. "
    "End your reply with one final line of the form\nANSWER: <your answer>"
)


@dataclass(frozen=True)
class Instance:
    """One generated task.

    ``answer`` is the canonical answer string. ``params`` holds the structured problem from
    which the prompt was rendered; solver A works on ``params``, solver B on the prompt text.
    ``effort`` is the structural difficulty measure (reference-solver work), see ``docs/DIAL.md``.
    """

    family: str
    dial: float
    index: int
    prompt: str
    answer: str
    params: dict[str, Any] = field(repr=False)
    effort: float = 0.0
    knobs: dict[str, Any] = field(default_factory=dict)

    @property
    def instance_id(self) -> str:
        return f"{self.family}-d{self.dial:.3f}-i{self.index}"

    def digest(self) -> str:
        """SHA-256 over the prompt and answer: identifies an item without revealing it."""
        payload = json.dumps([self.family, self.dial, self.index, self.prompt, self.answer])
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def to_public(self) -> dict[str, Any]:
        d = asdict(self)
        d.pop("params")
        d["instance_id"] = self.instance_id
        d["digest"] = self.digest()
        return d


def instance_rng(master_seed: str, family: str, dial: float, index: int) -> random.Random:
    """A ``random.Random`` seeded from a SHA-256 of the instance coordinates."""
    key = f"{master_seed}|{family}|{dial:.6f}|{index}".encode()
    return random.Random(int.from_bytes(hashlib.sha256(key).digest(), "big"))


def dial_int(rng: random.Random, dial: float, lo: int, hi: int) -> int:
    """Map ``dial`` in [0, 1] to an integer in [lo, hi] with stochastic rounding.

    The expected value is exactly ``lo + dial * (hi - lo)``, so difficulty moves continuously
    with the dial rather than in steps.
    """
    if not 0.0 <= dial <= 1.0:
        raise ValueError(f"dial must be in [0, 1], got {dial}")
    x = lo + dial * (hi - lo)
    base = int(x)
    return min(hi, base + (1 if rng.random() < x - base else 0))


def normalise(answer: str) -> str:
    """Canonical comparison form: trimmed, lower-case, inner whitespace collapsed,
    surrounding quotes/backticks/asterisks and a trailing full stop removed."""
    a, prev = answer, None
    while a != prev:
        prev = a
        a = a.strip().strip("`*\"'").rstrip(".")
    return " ".join(a.lower().split())
