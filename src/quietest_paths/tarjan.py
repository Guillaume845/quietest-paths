"""Version 3: Tarjan's offline LCA with a *weighted* disjoint-set forest.

Every vertex x stores ``par[x]`` and ``w[x]``, the loudest edge between x and
``par[x]``. When the DFS leaves a vertex c, we link c under its tree parent
with the weight of the edge (c, parent). Because we always link a finished
subtree *under its DFS parent* (no union by rank), the root of x's set is the
lowest vertex on x's root path that the DFS has not finished yet, and after a
``find(x)`` with path compression, ``w[x]`` is exactly the loudest edge from x
to that root.

This is the detail we originally got wrong: with union by rank the root of a
set is just some representative, so ``w[x]`` measured the path to the wrong
vertex (see ``tarjan_rank_buggy.py``).

Each query (a, b) is handled in two steps:
  1. when the second of its endpoints is finished, ``find`` of the other one
     gives LCA(a, b) and the query is parked in a bucket at the LCA;
  2. when the DFS finishes the LCA, both endpoints hang below it, so
     ``max(w[a], w[b])`` after compression is the answer.

Without union by rank the cost is O((n + q) log n) amortized in the worst case
(path compression alone), and close to linear on the trees we meet in practice.
"""

from .mst import kruskal, tree_adjacency


def answer_tarjan(n, edges, queries, root=1):
    adj = tree_adjacency(n, kruskal(n, edges))

    q_at = [[] for _ in range(n + 1)]
    answers = [0] * len(queries)
    for i, (a, b) in enumerate(queries):
        if a != b:
            q_at[a].append((b, i))
            q_at[b].append((a, i))

    par = list(range(n + 1))
    w = [0] * (n + 1)

    def find(x):
        path = []
        while par[x] != x:
            path.append(x)
            x = par[x]
        for y in reversed(path):
            p = par[y]
            if p != x:
                if w[p] > w[y]:
                    w[y] = w[p]
                par[y] = x
        return x

    finished = [False] * (n + 1)
    bucket = [[] for _ in range(n + 1)]

    tree_parent = [0] * (n + 1)
    tree_parent[root] = -1
    up_cost = [0] * (n + 1)
    next_child = [0] * (n + 1)
    stack = [root]
    while stack:
        u = stack[-1]
        nbrs = adj[u]
        i = next_child[u]
        # advance to the next child of u
        while i < len(nbrs) and nbrs[i][0] == tree_parent[u]:
            i += 1
        if i < len(nbrs):
            v, c = nbrs[i]
            next_child[u] = i + 1
            tree_parent[v] = u
            up_cost[v] = c
            stack.append(v)
            continue

        # post-order of u: all children are finished and linked under u
        stack.pop()
        finished[u] = True
        for other, qi in q_at[u]:
            if finished[other]:
                bucket[find(other)].append(qi)
        for qi in bucket[u]:
            a, b = queries[qi]
            wa = 0
            if a != u:
                find(a)
                wa = w[a]
            wb = 0
            if b != u:
                find(b)
                wb = w[b]
            answers[qi] = wa if wa >= wb else wb
        bucket[u] = None
        p = tree_parent[u]
        if p != -1:
            par[u] = p
            w[u] = up_cost[u]
    return answers
