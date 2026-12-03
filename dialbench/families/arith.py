"""Arithmetic chains: apply a list of integer operations to a starting number.

Dial knobs: number of steps (2-24), operand size, and the bound above which a
remainder step is inserted (larger numbers at higher dial).
"""

from __future__ import annotations

import random
import re

from ..core import ANSWER_INSTRUCTION, Instance, dial_int

NAME = "arith"


def _apply(value: int, op: str, arg: int) -> int:
    if op == "add":
        return value + arg
    if op == "sub":
        return value - arg
    if op == "mul":
        return value * arg
    if op == "mod":
        return value % arg
    raise ValueError(op)


def generate(rng: random.Random, dial: float, index: int) -> Instance:
    steps = dial_int(rng, dial, 2, 24)
    add_hi = 9 + int(dial * 990)
    mul_hi = 3 + int(dial * 16)
    bound = 10 ** (2 + dial_int(rng, dial, 0, 3))
    start = rng.randint(2, add_hi)
    ops: list[tuple[str, int]] = []
    value = start
    for _ in range(steps):
        if abs(value) > bound:
            op, arg = "mod", rng.randint(7, max(8, bound // 3))
        else:
            op = rng.choice(["add", "sub", "mul"])
            arg = rng.randint(2, mul_hi) if op == "mul" else rng.randint(2, add_hi)
        ops.append((op, arg))
        value = _apply(value, op, arg)
    params = {"start": start, "ops": ops}
    words = {
        "add": "Add {a}.",
        "sub": "Subtract {a}.",
        "mul": "Multiply by {a}.",
        "mod": "Replace the number by its remainder after division by {a} "
        "(the remainder is between 0 and {a} minus 1, also for negative numbers).",
    }
    lines = [f"{i}. " + words[op].format(a=arg) for i, (op, arg) in enumerate(ops, 1)]
    prompt = (
        f"Start with the number {start}. Apply these steps in order:\n"
        + "\n".join(lines)
        + "\nWhat is the final number?\n\n"
        + ANSWER_INSTRUCTION
    )
    effort = float(sum(len(str(abs(v))) for v in _trace(start, ops)))
    return Instance(
        NAME,
        dial,
        index,
        prompt,
        solve_a(params),
        params,
        effort,
        {"steps": steps, "add_hi": add_hi, "mul_hi": mul_hi, "bound": bound},
    )


def _trace(start: int, ops: list[tuple[str, int]]) -> list[int]:
    out, v = [start], start
    for op, arg in ops:
        v = _apply(v, op, arg)
        out.append(v)
    return out


def solve_a(params: dict) -> str:
    """Fold the structured operation list."""
    return str(_trace(params["start"], [tuple(o) for o in params["ops"]])[-1])


_START = re.compile(r"Start with the number (-?\d+)\.")
_STEP = re.compile(
    r"^\d+\. (Add|Subtract|Multiply by|Replace the number by its remainder after division by) (\d+)", re.M
)


def solve_b(prompt: str) -> str:
    """Parse the rendered prompt and evaluate it as one nested expression."""
    m = _START.search(prompt)
    if not m:
        raise ValueError("no start value")
    expr = m.group(1)
    for verb, num in _STEP.findall(prompt):
        sym = {"Add": "+", "Subtract": "-", "Multiply by": "*"}.get(verb, "%")
        expr = f"({expr} {sym} {num})"
    # Only digits, parentheses, spaces and + - * % reach eval; Python's % matches the stated rule.
    if not re.fullmatch(r"[\d()+\-*% ]+", expr):
        raise ValueError("unexpected token")
    return str(eval(expr, {"__builtins__": {}}, {}))  # noqa: S307
