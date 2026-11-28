"""Actual routes, not just their worst noise level.

The tree path between u and v is *a* quietest route, but often a silly one:
the spanning tree knows nothing about distance and may send you on a long
detour that is no louder, only longer. A more useful route is the shortest
one among all routes whose loudest street equals the optimum. That is a
two-step computation: get the bottleneck value t* from the KRT, then run
Dijkstra on lengths using only streets with noise <= t*.

Edges here are ``(u, v, noise, length)``.
"""

import heapq

from .krt import KRTOracle
from .mst import kruskal, root_tree, tree_path


def dijkstra_path(n, edges, source, target, max_noise=None):
    """Shortest route by length, optionally restricted to quiet enough edges.
    Returns ``(path, length)`` or ``(None, inf)``."""
    adj = [[] for _ in range(n + 1)]
    for u, v, c, length in edges:
        if max_noise is None or c <= max_noise:
            adj[u].append((v, length))
            adj[v].append((u, length))
    dist = [float("inf")] * (n + 1)
    prev = [0] * (n + 1)
    dist[source] = 0.0
    heap = [(0.0, source)]
    while heap:
        d, x = heapq.heappop(heap)
        if d > dist[x]:
            continue
        if x == target:
            break
        for y, length in adj[x]:
            nd = d + length
            if nd < dist[y]:
                dist[y] = nd
                prev[y] = x
                heapq.heappush(heap, (nd, y))
    if dist[target] == float("inf"):
        return None, float("inf")
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    return path[::-1], dist[target]


class RoutePlanner:
    """Precomputes the KRT and the spanning tree once, then plans routes."""

    def __init__(self, n, edges):
        self.n = n
        self.edges = edges
        noise_edges = [(u, v, c) for u, v, c, _ in edges]
        self.oracle = KRTOracle(n, noise_edges)
        self.parent, _, self.depth, _ = root_tree(n, kruskal(n, noise_edges))

    def bottleneck(self, u, v):
        return self.oracle.query(u, v)

    def tree_route(self, u, v):
        return tree_path(self.parent, self.depth, u, v)

    def shortest_route(self, u, v):
        return dijkstra_path(self.n, self.edges, u, v)

    def quiet_short_route(self, u, v):
        return dijkstra_path(self.n, self.edges, u, v, max_noise=self.bottleneck(u, v))
