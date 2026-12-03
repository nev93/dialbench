"""Logic-grid puzzles (zebra puzzles) with a unique solution.

Dial knobs: number of houses (2-5) and attributes per house (2-4, names included).
Clues are added until the solution is unique, then redundant clues are removed, so every
published clue set is minimal.
"""

from __future__ import annotations

import itertools
import random
import re

from ..core import ANSWER_INSTRUCTION, Instance, dial_int

NAME = "zebra"
VOCAB = {
    "name": ["Alice", "Bruno", "Chloe", "Dmitri", "Elena"],
    "color": ["red", "green", "blue", "white", "yellow"],
    "pet": ["cat", "dog", "fish", "parrot", "rabbit"],
    "drink": ["tea", "coffee", "milk", "juice", "water"],
}
ATTRS = list(VOCAB)


def phrase(attr: str, value: str) -> str:
    return {
        "name": value,
        "color": f"the person in the {value} house",
        "pet": f"the {value} owner",
        "drink": f"the {value} drinker",
    }[attr]


def _cap(s: str) -> str:
    return s[0].upper() + s[1:]


def render_clue(c: list) -> str:
    kind = c[0]
    if kind in ("pos", "notpos"):
        _, (attr, val), k = c
        verb = "lives" if kind == "pos" else "does not live"
        return f"{_cap(phrase(attr, val))} {verb} in house {k + 1}."
    _, (a1, v1), (a2, v2) = c
    p1, p2 = phrase(a1, v1), phrase(a2, v2)
    return _cap(
        {
            "same": f"{p1} and {p2} are the same person.",
            "left": f"{p1} lives directly left of {p2}.",
            "before": f"{p1} lives somewhere left of {p2}.",
            "next": f"{p1} and {p2} live next to each other.",
        }[kind]
    )


def _holds(c: list, pos: dict) -> bool:
    """``pos`` maps (attr, value) -> house index."""
    kind = c[0]
    if kind == "pos":
        return pos[tuple(c[1])] == c[2]
    if kind == "notpos":
        return pos[tuple(c[1])] != c[2]
    x, y = pos[tuple(c[1])], pos[tuple(c[2])]
    return {
        "same": x == y,
        "left": x + 1 == y,
        "before": x < y,
        "next": abs(x - y) == 1,
    }[kind]


def _items(c: list) -> list[tuple]:
    return [tuple(c[1])] if c[0] in ("pos", "notpos") else [tuple(c[1]), tuple(c[2])]


def count_a(n: int, attrs: list[str], clues: list, limit: int = 2) -> tuple[int, dict | None, int]:
    """Solver A: place one attribute value at a time (attribute-major), checking each clue as
    soon as its last item is placed. Returns (solutions found up to ``limit``, one solution,
    search nodes)."""
    order = [(a, v) for a in attrs for v in VOCAB[a][:n]]
    rank = {it: i for i, it in enumerate(order)}
    check_at: list[list] = [[] for _ in order]
    for c in clues:
        check_at[max(rank[i] for i in _items(c))].append(c)
    used = {a: [False] * n for a in attrs}
    pos: dict[tuple, int] = {}
    found: list[dict] = []
    nodes = 0

    def rec(k: int) -> None:
        nonlocal nodes
        if k == len(order):
            found.append(dict(pos))
            return
        a, v = order[k]
        for h in range(n):
            if used[a][h]:
                continue
            nodes += 1
            pos[(a, v)] = h
            used[a][h] = True
            if all(_holds(c, pos) for c in check_at[k]):
                rec(k + 1)
            used[a][h] = False
            del pos[(a, v)]
            if len(found) >= limit:
                return

    rec(0)
    return len(found), (found[0] if found else None), nodes


def generate(rng: random.Random, dial: float, index: int) -> Instance:
    n = dial_int(rng, dial, 2, 5)
    m = dial_int(rng, dial, 2, 4)
    attrs = ["name"] + rng.sample(ATTRS[1:], m - 1)
    truth: dict[tuple, int] = {}
    for a in attrs:
        houses = list(range(n))
        rng.shuffle(houses)
        for v, h in zip(VOCAB[a][:n], houses, strict=True):
            truth[(a, v)] = h
    items = sorted(truth)

    def random_true_clue() -> list:
        while True:
            kind = rng.choice(["pos", "notpos", "same", "left", "before", "next", "same", "next"])
            if kind in ("pos", "notpos"):
                it = rng.choice(items)
                k = (
                    truth[it]
                    if kind == "pos"
                    else rng.choice([h for h in range(n) if h != truth[it]] or [-1])
                )
                c = [kind, list(it), k]
            else:
                i1, i2 = rng.sample(items, 2)
                if i1[0] == i2[0] and kind == "same":
                    continue
                c = [kind, list(i1), list(i2)]
            if (c[0] != "notpos" or c[2] >= 0) and _holds(c, truth):
                return c

    clues: list = []
    while count_a(n, attrs, clues)[0] > 1:
        clues.append(random_true_clue())
    for c in list(clues):
        trial = [x for x in clues if x is not c]
        if count_a(n, attrs, trial)[0] == 1:
            clues = trial
    rng.shuffle(clues)
    q_attr = rng.choice(attrs[1:])
    q_val = rng.choice(VOCAB[q_attr][:n])
    who = next(v for (a, v), h in truth.items() if a == "name" and h == truth[(q_attr, q_val)])
    params = {"n": n, "attrs": attrs, "clues": clues, "question": [q_attr, q_val]}
    listing = "; ".join(f"{a}s: {', '.join(VOCAB[a][:n])}" for a in attrs)
    prompt = (
        f"There are {n} houses in a row, numbered 1 to {n} from left to right. Each house has "
        f"one person, and each attribute value below belongs to exactly one house ({listing}).\n"
        "Clues:\n"
        + "\n".join(f"{i}. {render_clue(c)}" for i, c in enumerate(clues, 1))
        + f"\nWhat is the name of {phrase(q_attr, q_val)}?\n\n"
        + ANSWER_INSTRUCTION
    )
    _, _, work = count_b(prompt)
    assert solve_a(params) == who
    return Instance(
        NAME,
        dial,
        index,
        prompt,
        who,
        params,
        float(work),
        {"houses": n, "attributes": m, "clues": len(clues)},
    )


def solve_a(params: dict) -> str:
    cnt, sol, _ = count_a(params["n"], params["attrs"], params["clues"], limit=2)
    if cnt != 1:
        raise ValueError(f"expected a unique solution, found {cnt}")
    qa, qv = params["question"]
    h = sol[(qa, qv)]
    return next(v for (a, v), hh in sol.items() if a == "name" and hh == h)


# ---- solver B: parse the prompt text, then fill houses left to right ----

_HDR = re.compile(r"There are (\d+) houses")
_LIST = re.compile(r"\((.*)\)\.\nClues:")
_CLUE = re.compile(r"^\d+\. (.*)$", re.M)
_Q = re.compile(r"What is the name of (.*)\?")


def _phrase_table(n: int, attrs: list[str]) -> dict[str, tuple]:
    return {phrase(a, v).lower(): (a, v) for a in attrs for v in VOCAB[a][:n]}


def _parse_clue(text: str, table: dict[str, tuple]) -> list:
    t = text.rstrip(".")
    tl = t[0].lower() + t[1:]
    pats = [
        (r"(.+) does not live in house (\d+)", "notpos"),
        (r"(.+) lives in house (\d+)", "pos"),
        (r"(.+) and (.+) are the same person", "same"),
        (r"(.+) lives directly left of (.+)", "left"),
        (r"(.+) lives somewhere left of (.+)", "before"),
        (r"(.+) and (.+) live next to each other", "next"),
    ]
    for pat, kind in pats:
        m = re.fullmatch(pat, tl)
        if not m:
            continue
        if kind in ("pos", "notpos"):
            return [kind, table[m.group(1).lower()], int(m.group(2)) - 1]
        return [kind, table[m.group(1).lower()], table[m.group(2).lower()]]
    raise ValueError(f"unparsed clue: {text}")


def count_b(prompt: str, limit: int = 2) -> tuple[int, dict | None, int]:
    n = int(_HDR.search(prompt).group(1))
    attrs = [seg.split(":")[0][:-1] for seg in _LIST.search(prompt).group(1).split("; ")]
    table = _phrase_table(n, attrs)
    clues = [_parse_clue(c, table) for c in _CLUE.findall(prompt)]
    # House-major search: choose the full value tuple of house 0, then house 1, ...
    # Unary clues filter the candidates per house; binary clues are checked once both items
    # are placed, and only when the current house placed one of them.
    allowed = {(a, v): set(range(n)) for a in attrs for v in VOCAB[a][:n]}
    binary = []
    for c in clues:
        it = tuple(c[1])
        if c[0] == "pos":
            allowed[it] &= {c[2]}
        elif c[0] == "notpos":
            allowed[it].discard(c[2])
        else:
            binary.append((c, it, tuple(c[2])))
    touching: dict[tuple, list] = {it: [] for it in allowed}
    for b in binary:
        touching[b[1]].append(b)
        touching[b[2]].append(b)
    used = {a: set() for a in attrs}
    pos: dict[tuple, int] = {}
    found: list[dict] = []
    nodes = 0

    def rec(h: int) -> None:
        nonlocal nodes
        if h == n:
            found.append(dict(pos))
            return
        choices = [[v for v in VOCAB[a][:n] if v not in used[a] and h in allowed[(a, v)]] for a in attrs]
        for combo in itertools.product(*choices):
            nodes += 1
            placed = list(zip(attrs, combo, strict=True))
            for it in placed:
                pos[it] = h
                used[it[0]].add(it[1])
            ok = all(_holds(c, pos) for it in placed for c, i1, i2 in touching[it] if i1 in pos and i2 in pos)
            if ok:
                rec(h + 1)
            for it in placed:
                del pos[it]
                used[it[0]].discard(it[1])
            if len(found) >= limit:
                return

    rec(0)
    return len(found), (found[0] if found else None), nodes


def solve_b(prompt: str) -> str:
    cnt, sol, _ = count_b(prompt)
    if cnt != 1:
        raise ValueError(f"expected a unique solution, found {cnt}")
    n = int(_HDR.search(prompt).group(1))
    attrs = [seg.split(":")[0][:-1] for seg in _LIST.search(prompt).group(1).split("; ")]
    target = _phrase_table(n, attrs)[_Q.search(prompt).group(1).lower()]
    h = sol[target]
    return next(v for (a, v), hh in sol.items() if a == "name" and hh == h)
