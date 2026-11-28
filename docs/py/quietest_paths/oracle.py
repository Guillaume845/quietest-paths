"""Reference answers computed straight from the definition, used by the tests.

This deliberately ignores spanning trees: it runs a "minimax Dijkstra" on the
original graph, where the length of a path is its loudest edge. If the tree
based algorithms agree with it, the MST argument is confirmed numerically
rather than assumed.
"""

import heapq


def minimax_from(n, edges, source):
    """Loudest edge on the best route from ``source`` to every vertex."""
    adj = [[] for _ in range(n + 1)]
    for u, v, c in edges:
        adj[u].append((v, c))
        adj[v].append((u, c))
    best = [None] * (n + 1)
    heap = [(0, source)]
    while heap:
        d, x = heapq.heappop(heap)
        if best[x] is not None:
            continue
        best[x] = d
        for y, c in adj[x]:
            if best[y] is None:
                heapq.heappush(heap, (d if d >= c else c, y))
    return best


def answer_oracle(n, edges, queries):
    cache = {}
    answers = []
    for u, v in queries:
        if u not in cache:
            cache[u] = minimax_from(n, edges, u)
        answers.append(cache[u][v])
    return answers
