"""Glue between the web page and the package, run inside Pyodide.

The page only draws; every route and every component is computed here by
the same code as in src/quietest_paths.
"""

import json

from quietest_paths.routes import RoutePlanner
from quietest_paths.unionfind import UnionFind

with open("/home/pyodide/paris.json") as f:
    DATA = json.load(f)
N = DATA["n"]
EDGES = [tuple(e) for e in DATA["edges"]]
PLANNER = RoutePlanner(N, EDGES)
NOISE = {}
for u, v, c, _ in EDGES:
    NOISE[(u, v)] = NOISE[(v, u)] = c


def _loudest(path):
    return max((NOISE[(a, b)] for a, b in zip(path, path[1:])), default=0)


def route(a, b):
    short, short_len = PLANNER.shortest_route(a, b)
    quiet, quiet_len = PLANNER.quiet_short_route(a, b)
    return json.dumps({
        "bottleneck": PLANNER.bottleneck(a, b),
        "shortest": {"path": short, "length": short_len, "loudest": _loudest(short)},
        "quiet": {"path": quiet, "length": quiet_len, "loudest": _loudest(quiet)},
    })


def components(t):
    """Component label of every vertex using only streets with noise <= t
    (a horizontal cut of the Kruskal reconstruction tree)."""
    uf = UnionFind(N + 1)
    for u, v, c, _ in EDGES:
        if c <= t:
            uf.union(u, v)
    return json.dumps([uf.find(x) for x in range(N + 1)])
