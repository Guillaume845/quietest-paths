"""Random instances, shaped like the large official ones.

A random spanning tree guarantees connectivity; extra edges join uniformly
random pairs (self loops and parallel edges are allowed, as in the official
data); noise levels are uniform integers. Special families stress specific
weaknesses: a long path (depth n), a star (depth 1) and all-equal noise.
"""

import random


def random_instance(n, m, q, max_noise=10**5, seed=0, family="random"):
    rng = random.Random(seed)
    if family == "path":
        edges = [(i, i + 1, rng.randint(0, max_noise)) for i in range(1, n)]
    elif family == "star":
        edges = [(1, i, rng.randint(0, max_noise)) for i in range(2, n + 1)]
    else:
        edges = [(i, rng.randint(1, i - 1), rng.randint(0, max_noise)) for i in range(2, n + 1)]
    while len(edges) < m:
        edges.append((rng.randint(1, n), rng.randint(1, n), rng.randint(0, max_noise)))
    if family == "equal":
        edges = [(u, v, 7) for u, v, _ in edges]
    if family in ("random", "equal"):
        # relabel so that vertex 1 is not special and the tree is not "sorted"
        perm = list(range(1, n + 1))
        rng.shuffle(perm)
        perm.insert(0, 0)
        edges = [(perm[u], perm[v], c) for u, v, c in edges]
    rng.shuffle(edges)
    queries = [(rng.randint(1, n), rng.randint(1, n)) for _ in range(q)]
    return n, edges, queries
