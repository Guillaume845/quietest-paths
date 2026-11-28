"""Version 1: walk the spanning tree for every query.

Correct, and the first thing anyone would write, but each query costs O(n):
with 500 000 queries on a 200 000 vertex tree that is hopeless.
"""

from .mst import kruskal, tree_adjacency


def answer_naive(n, edges, queries):
    adj = tree_adjacency(n, kruskal(n, edges))
    answers = []
    seen = [0] * (n + 1)
    stamp = 0
    for u, v in queries:
        stamp += 1
        stack = [(u, 0)]
        seen[u] = stamp
        result = 0
        while stack:
            x, worst = stack.pop()
            if x == v:
                result = worst
                break
            for y, c in adj[x]:
                if seen[y] != stamp:
                    seen[y] = stamp
                    stack.append((y, worst if worst >= c else c))
        answers.append(result)
    return answers
