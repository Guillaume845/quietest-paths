import random

from quietest_paths.routes import RoutePlanner, dijkstra_path


def grid(w, h, seed=0):
    rng = random.Random(seed)
    idx = lambda x, y: 1 + x + w * y
    edges = []
    for y in range(h):
        for x in range(w):
            if x + 1 < w:
                edges.append((idx(x, y), idx(x + 1, y), rng.randint(40, 80), 1.0 + rng.random()))
            if y + 1 < h:
                edges.append((idx(x, y), idx(x, y + 1), rng.randint(40, 80), 1.0 + rng.random()))
    return w * h, edges


def worst_on(path, edges):
    noise = {}
    for u, v, c, _ in edges:
        noise[(u, v)] = min(c, noise.get((u, v), c))
        noise[(v, u)] = noise[(u, v)]
    return max((noise[(a, b)] for a, b in zip(path, path[1:])), default=0)


def test_routes():
    n, edges = grid(12, 9)
    planner = RoutePlanner(n, edges)
    rng = random.Random(1)
    for _ in range(40):
        u, v = rng.randint(1, n), rng.randint(1, n)
        t = planner.bottleneck(u, v)
        tree = planner.tree_route(u, v)
        quiet, quiet_len = planner.quiet_short_route(u, v)
        short, short_len = planner.shortest_route(u, v)
        assert worst_on(tree, edges) == t
        assert worst_on(quiet, edges) == t
        assert worst_on(short, edges) >= t
        assert short_len <= quiet_len + 1e-9


def test_dijkstra_unreachable():
    path, length = dijkstra_path(3, [(1, 2, 5, 1.0)], 1, 3)
    assert path is None
