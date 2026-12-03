"""Counting orderings: how many ways can tasks be ordered under "X before Y" rules?

The answer is the number of linear extensions of a random partial order.
Dial knobs: number of tasks (3-9) and number of rules.
"""

from __future__ import annotations

import random
import re
from functools import cache

from ..core import ANSWER_INSTRUCTION, Instance, dial_int

NAME = "count"
TASKS = ["P", "Q", "R", "S", "T", "U", "V", "W", "X"]


def generate(rng: random.Random, dial: float, index: int) -> Instance:
    n = dial_int(rng, dial, 3, 9)
    k = dial_int(rng, dial, max(1, n // 2), n + 2)
    labels = TASKS[:n]
    hidden = labels[:]
    rng.shuffle(hidden)
    pairs: set[tuple[str, str]] = set()
    tries = 0
    while len(pairs) < k and tries < 200:
        tries += 1
        i, j = sorted(rng.sample(range(n), 2))
        pairs.add((hidden[i], hidden[j]))
    rules = sorted(pairs)
    rng.shuffle(rules)
    params = {"labels": labels, "rules": [list(r) for r in rules]}
    prompt = (
        f"Tasks {', '.join(labels[:-1])} and {labels[-1]} must each be done exactly once, one at "
        "a time, in some order. These rules must hold:\n"
        + "\n".join(f"- {a} must be done before {b}." for a, b in rules)
        + "\nHow many different orders satisfy all the rules?\n\n"
        + ANSWER_INSTRUCTION
    )
    answer, states = _dp(prompt)
    return Instance(
        NAME,
        dial,
        index,
        prompt,
        str(answer),
        params,
        float(states),
        {"tasks": n, "rules": len(rules)},
    )


def solve_a(params: dict) -> str:
    """Enumerate orders by backtracking: repeatedly place any task whose predecessors are done."""
    labels = params["labels"]
    preds = {t: {a for a, b in params["rules"] if b == t} for t in labels}
    done: set[str] = set()

    def rec() -> int:
        if len(done) == len(labels):
            return 1
        total = 0
        for t in labels:
            if t not in done and preds[t] <= done:
                done.add(t)
                total += rec()
                done.remove(t)
        return total

    return str(rec())


_LABELS = re.compile(r"^Tasks (.*) must each be done", re.M)
_RULE = re.compile(r"^- (\w) must be done before (\w)\.$", re.M)


def _dp(prompt: str) -> tuple[int, int]:
    head = _LABELS.search(prompt).group(1).replace(" and ", ", ")
    labels = [x.strip() for x in head.split(",")]
    idx = {t: i for i, t in enumerate(labels)}
    need = [0] * len(labels)
    for a, b in _RULE.findall(prompt):
        need[idx[b]] |= 1 << idx[a]
    full = (1 << len(labels)) - 1

    @cache
    def ways(mask: int) -> int:
        if mask == full:
            return 1
        return sum(
            ways(mask | 1 << i) for i in range(len(labels)) if not mask >> i & 1 and need[i] & mask == need[i]
        )

    result = ways(0)
    return result, ways.cache_info().currsize


def solve_b(prompt: str) -> str:
    """Parse the prompt and count with dynamic programming over subsets of finished tasks."""
    return str(_dp(prompt)[0])
