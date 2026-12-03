"""Shortest route in a weighted road network.

Dial knobs: number of towns (4-22), extra roads beyond a spanning tree, and road lengths.
"""

from __future__ import annotations

import heapq
import random
import re
from collections import deque

from ..core import ANSWER_INSTRUCTION, Instance, dial_int

NAME = "graph"
TOWNS = (
    "Abbot Brill Carno Dunmore Eskar Fenwick Galt Harlow Isel Jarrow Kelso Lomond Marsh Norby "
    "Orrin Pellam Quarry Rusk Selby Tarrow Ulver Vance Wexley Yarrow Zennor"
).split()


def generate(rng: random.Random, dial: float, index: int) -> Instance:
    n = dial_int(rng, dial, 4, 22)
    extra = dial_int(rng, dial, 1, 2 * n)
    wmax = 5 + int(dial * 45)
    names = rng.sample(TOWNS, n)
    edges: dict[tuple[int, int], int] = {}
    order = list(range(n))
    rng.shuffle(order)
    for i in range(1, n):
        a, b = order[i], order[rng.randrange(i)]
        edges[(min(a, b), max(a, b))] = rng.randint(1, wmax)
    tries = 0
    while len(edges) < n - 1 + extra and tries < 50 * n:
        tries += 1
        a, b = rng.sample(range(n), 2)
        edges.setdefault((min(a, b), max(a, b)), rng.randint(1, wmax))
    src, dst = _far_pair(n, edges, rng)
    params = {
        "names": names,
        "edges": [[a, b, w] for (a, b), w in sorted(edges.items())],
        "src": src,
        "dst": dst,
    }
    lines = [f"- {names[a]} to {names[b]}: {w} km" for a, b, w in params["edges"]]
    rng.shuffle(lines)
    prompt = (
        "Roads run both ways between these towns, with these lengths:\n"
        + "\n".join(lines)
        + f"\nWhat is the length in km of the shortest route from {names[src]} to {names[dst]}?\n\n"
        + ANSWER_INSTRUCTION
    )
    dist, work = _dijkstra(n, params["edges"], src)
    return Instance(
        NAME,
        dial,
        index,
        prompt,
        str(dist[dst]),
        params,
        float(work),
        {"towns": n, "roads": len(edges), "max_length": wmax},
    )


def _far_pair(n: int, edges: dict, rng: random.Random) -> tuple[int, int]:
    adj: dict[int, list[int]] = {i: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    src = rng.randrange(n)
    hops = {src: 0}
    q = deque([src])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in hops:
                hops[v] = hops[u] + 1
                q.append(v)
    far = max(hops.values())
    return src, rng.choice(sorted(v for v, h in hops.items() if h == far))


def _dijkstra(n: int, edges: list, src: int) -> tuple[list[float], int]:
    adj: dict[int, list[tuple[int, int]]] = {i: [] for i in range(n)}
    for a, b, w in edges:
        adj[a].append((b, w))
        adj[b].append((a, w))
    dist = [float("inf")] * n
    dist[src] = 0
    heap = [(0, src)]
    work = 0
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            work += 1
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(heap, (d + w, v))
    return dist, work


def solve_a(params: dict) -> str:
    """Dijkstra with a binary heap on the structured graph."""
    dist, _ = _dijkstra(len(params["names"]), params["edges"], params["src"])
    return str(int(dist[params["dst"]]))


_EDGE = re.compile(r"^- (\w+) to (\w+): (\d+) km$", re.M)
_ASK = re.compile(r"shortest route from (\w+) to (\w+)\?")


def solve_b(prompt: str) -> str:
    """Parse the prompt and run Floyd-Warshall over all pairs."""
    triples = _EDGE.findall(prompt)
    src, dst = _ASK.search(prompt).groups()
    nodes = sorted({t for a, b, _ in triples for t in (a, b)})
    idx = {t: i for i, t in enumerate(nodes)}
    inf = 10**12
    n = len(nodes)
    d = [[0 if i == j else inf for j in range(n)] for i in range(n)]
    for a, b, w in triples:
        i, j = idx[a], idx[b]
        d[i][j] = d[j][i] = min(d[i][j], int(w))
    for k in range(n):
        dk = d[k]
        for i in range(n):
            dik = d[i][k]
            row = d[i]
            for j in range(n):
                if dik + dk[j] < row[j]:
                    row[j] = dik + dk[j]
    return str(d[idx[src]][idx[dst]])
