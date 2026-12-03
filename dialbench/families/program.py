"""Program tracing: run a short integer program with loops and conditionals in your head.

Dial knobs: number of statements (3-16), loop repeat counts (1-8), nesting depth (0-2), and
whether conditionals appear (from dial 0.4).
"""

from __future__ import annotations

import random
import re

from ..core import ANSWER_INSTRUCTION, Instance, dial_int

NAME = "program"
REGS = ["a", "b", "c", "d"]
STEP_CAP = 20000


def _gen_block(rng: random.Random, dial: float, budget: list[int], depth: int, regs: list[str]) -> list:
    block: list = []
    max_depth = dial_int(rng, dial, 0, 2)
    while budget[0] > 0:
        budget[0] -= 1
        roll = rng.random()
        if depth < max_depth and roll < 0.25 and budget[0] >= 2:
            k = dial_int(rng, dial, 2, 8)
            inner = _gen_block(rng, dial, [min(budget[0], rng.randint(1, 3))], depth + 1, regs)
            budget[0] -= len(inner)
            block.append(["repeat", k, inner])
        elif dial >= 0.4 and roll < 0.4:
            x, y = rng.sample(regs, 2)
            block.append(["if_gt", x, y, _stmt(rng, dial, regs)])
        else:
            block.append(_stmt(rng, dial, regs))
        if depth > 0 and rng.random() < 0.3:
            break
    return block


def _stmt(rng: random.Random, dial: float, regs: list[str]) -> list:
    x = rng.choice(regs)
    op = rng.choice(["add", "sub", "mul", "mod", "addc", "copy"])
    if op in ("add", "sub"):
        return [op, x, rng.choice(regs)]
    if op == "mul":
        return [op, x, rng.randint(2, 3 + int(dial * 4))]
    if op == "mod":
        return [op, x, rng.randint(5, 20 + int(dial * 80))]
    if op == "addc":
        return [op, x, rng.randint(1, 9 + int(dial * 40))]
    return [op, x, rng.choice([r for r in regs if r != x])]


def _render_stmt(s: list) -> str:
    op, x, y = s
    return {
        "add": f"{x} = {x} + {y}",
        "sub": f"{x} = {x} - {y}",
        "mul": f"{x} = {x} * {y}",
        "mod": f"{x} = {x} % {y}",
        "addc": f"{x} = {x} + {y}",
        "copy": f"{x} = {y}",
    }[op]


def _render(block: list, indent: int = 0) -> list[str]:
    pad = "    " * indent
    out = []
    for s in block:
        if s[0] == "repeat":
            out.append(f"{pad}repeat {s[1]} times:")
            out.extend(_render(s[2], indent + 1))
        elif s[0] == "if_gt":
            out.append(f"{pad}if {s[1]} > {s[2]}: {_render_stmt(s[3])}")
        else:
            out.append(pad + _render_stmt(s))
    return out


def _run(block: list, env: dict, counter: list[int]) -> None:
    for s in block:
        counter[0] += 1
        if counter[0] > STEP_CAP:
            raise OverflowError("program too long")
        if s[0] == "repeat":
            for _ in range(s[1]):
                _run(s[2], env, counter)
        elif s[0] == "if_gt":
            if env[s[1]] > env[s[2]]:
                _run([s[3]], env, counter)
        else:
            op, x, y = s
            v = env[y] if isinstance(y, str) else y
            if op in ("add", "addc"):
                env[x] += v
            elif op == "sub":
                env[x] -= v
            elif op == "mul":
                env[x] *= v
            elif op == "mod":
                env[x] %= v
            else:
                env[x] = v


def generate(rng: random.Random, dial: float, index: int) -> Instance:
    n_regs = dial_int(rng, dial, 2, 4)
    regs = REGS[:n_regs]
    while True:
        budget = dial_int(rng, dial, 3, 16)
        init = {r: rng.randint(0, 9 + int(dial * 20)) for r in regs}
        body = _gen_block(rng, dial, [budget], 0, regs)
        target = rng.choice(regs)
        params = {"init": init, "body": body, "target": target}
        try:
            env, steps = _exec_a(params)
        except OverflowError:
            continue
        if abs(env[target]) <= 10**9:
            break
    lines = [f"{r} = {v}" for r, v in init.items()] + _render(body)
    prompt = (
        "Run this program. All values are integers; `%` is the remainder after division and is "
        "never negative (for example -7 % 5 = 3). `repeat k times:` runs the indented lines below "
        "it k times, and `if x > y: ...` runs its statement only when the condition is true.\n\n"
        "```\n" + "\n".join(lines) + "\n```\n\n"
        f"What is the value of {target} after the program finishes?\n\n" + ANSWER_INSTRUCTION
    )
    return Instance(
        NAME,
        dial,
        index,
        prompt,
        str(env[target]),
        params,
        float(steps),
        {"registers": n_regs, "statements": len(lines) - n_regs, "executed_steps": steps},
    )


def _exec_a(params: dict) -> tuple[dict, int]:
    env = dict(params["init"])
    counter = [0]
    _run(params["body"], env, counter)
    return env, counter[0]


def solve_a(params: dict) -> str:
    """Tree-walking interpreter over the structured program."""
    env, _ = _exec_a(params)
    return str(env[params["target"]])


_CODE = re.compile(r"```\n(.*?)\n```", re.S)
_TARGET = re.compile(r"What is the value of (\w) after")
_LINE = re.compile(r"^( *)(repeat (\d+) times:|if (\w) > (\w): (\w) = (.+)|(\w) = (.+))$")


def solve_b(prompt: str) -> str:
    """Translate the prompt's program text line by line into Python source and execute it."""
    src = []
    for raw in _CODE.search(prompt).group(1).split("\n"):
        m = _LINE.match(raw)
        if not m:
            raise ValueError(f"unparsed line: {raw!r}")
        pad = m.group(1)
        if m.group(3):
            src.append(f"{pad}for _ in range({int(m.group(3))}):")
        elif m.group(4):
            src.append(f"{pad}if {m.group(4)} > {m.group(5)}: {m.group(6)} = {_safe(m.group(7))}")
        else:
            src.append(f"{pad}{m.group(8)} = {_safe(m.group(9))}")
    env: dict = {}
    exec("\n".join(src), {"__builtins__": {"range": range}}, env)  # noqa: S102
    return str(env[_TARGET.search(prompt).group(1)])


def _safe(expr: str) -> str:
    if not re.fullmatch(r"[a-d0-9 +\-*%]+", expr):
        raise ValueError(f"unexpected expression {expr!r}")
    return expr
