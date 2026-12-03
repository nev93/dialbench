"""String editing: apply a sequence of edits to a word and report the result.

Dial knobs: starting length (4-14) and number of edits (1-12).
"""

from __future__ import annotations

import random
import re
import string

from ..core import ANSWER_INSTRUCTION, Instance, dial_int

NAME = "strings"


def generate(rng: random.Random, dial: float, index: int) -> Instance:
    length = dial_int(rng, dial, 4, 14)
    n_ops = dial_int(rng, dial, 1, 12)
    word = "".join(rng.choice(string.ascii_uppercase) for _ in range(length))
    cur = list(word)
    ops: list[list] = []
    for _ in range(n_ops):
        kinds = ["reverse", "swap", "rotate", "replace", "insert"] + (["delete"] if len(cur) > 3 else [])
        kind = rng.choice(kinds)
        if kind == "swap":
            i, j = sorted(rng.sample(range(len(cur)), 2))
            op = [kind, i, j]
        elif kind == "rotate":
            op = [kind, rng.randint(1, len(cur) - 1)]
        elif kind == "delete":
            op = [kind, rng.randrange(len(cur))]
        elif kind == "insert":
            op = [kind, rng.choice(string.ascii_uppercase), rng.randint(0, len(cur))]
        elif kind == "replace":
            src = rng.choice(cur)
            op = [kind, src, rng.choice([c for c in string.ascii_uppercase if c != src])]
        else:
            op = [kind]
        ops.append(op)
        cur = _apply_list(cur, op)
    params = {"word": word, "ops": ops}
    prompt = (
        f"Start with the string {word}. Positions are counted from 1 at the left. Apply these edits "
        "in order, each to the result of the previous one:\n"
        + "\n".join(f"{i}. {_render(op)}" for i, op in enumerate(ops, 1))
        + "\nWhat is the final string?\n\n"
        + ANSWER_INSTRUCTION
    )
    return Instance(
        NAME,
        dial,
        index,
        prompt,
        "".join(cur),
        params,
        float(n_ops * length),
        {"length": length, "edits": n_ops},
    )


def _render(op: list) -> str:
    k = op[0]
    if k == "reverse":
        return "Reverse the whole string."
    if k == "swap":
        return f"Swap the letters at positions {op[1] + 1} and {op[2] + 1}."
    if k == "rotate":
        return f"Move the first {op[1]} letters to the end, keeping their order."
    if k == "delete":
        return f"Delete the letter at position {op[1] + 1}."
    if k == "insert":
        return f"Insert the letter {op[1]} so that it becomes position {op[2] + 1}."
    return f"Replace every {op[1]} with {op[2]}."


def _apply_list(cur: list[str], op: list) -> list[str]:
    cur = cur[:]
    k = op[0]
    if k == "reverse":
        cur.reverse()
    elif k == "swap":
        cur[op[1]], cur[op[2]] = cur[op[2]], cur[op[1]]
    elif k == "rotate":
        for _ in range(op[1]):
            cur.append(cur.pop(0))
    elif k == "delete":
        cur.pop(op[1])
    elif k == "insert":
        cur.insert(op[2], op[1])
    else:
        cur = [op[2] if c == op[1] else c for c in cur]
    return cur


def solve_a(params: dict) -> str:
    """Apply the structured edits to a list of characters."""
    cur = list(params["word"])
    for op in params["ops"]:
        cur = _apply_list(cur, op)
    return "".join(cur)


_WORD = re.compile(r"Start with the string ([A-Z]+)\.")
_STEP = re.compile(r"^\d+\. (.*)$", re.M)


def solve_b(prompt: str) -> str:
    """Parse the edit sentences and apply them with string slicing."""
    s = _WORD.search(prompt).group(1)
    for line in _STEP.findall(prompt):
        if line == "Reverse the whole string.":
            s = s[::-1]
        elif m := re.fullmatch(r"Swap the letters at positions (\d+) and (\d+)\.", line):
            i, j = int(m.group(1)) - 1, int(m.group(2)) - 1
            s = s[:i] + s[j] + s[i + 1 : j] + s[i] + s[j + 1 :]
        elif m := re.fullmatch(r"Move the first (\d+) letters to the end, keeping their order\.", line):
            r = int(m.group(1))
            s = s[r:] + s[:r]
        elif m := re.fullmatch(r"Delete the letter at position (\d+)\.", line):
            i = int(m.group(1)) - 1
            s = s[:i] + s[i + 1 :]
        elif m := re.fullmatch(r"Insert the letter ([A-Z]) so that it becomes position (\d+)\.", line):
            i = int(m.group(2)) - 1
            s = s[:i] + m.group(1) + s[i:]
        elif m := re.fullmatch(r"Replace every ([A-Z]) with ([A-Z])\.", line):
            s = s.replace(m.group(1), m.group(2))
        else:
            raise ValueError(f"unparsed edit: {line}")
    return s
