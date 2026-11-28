"""Tarjan with union by rank, kept on purpose. It is wrong.

This is the natural way to write Tarjan with path maxima, following the
textbook algorithm (with an explicit stack instead of recursion). It finds the LCA correctly, but the maximum on
the path from an endpoint to the LCA is computed with a disjoint-set forest
that uses union by rank. With rank, the root of a set is not the LCA but an
arbitrary representative, so ``max_noise[x]`` describes the path from x to
that representative. Edges between the representative and the LCA are
counted when they should not be, and edges between x and the LCA can be
missed.

``tests/test_correctness.py`` keeps the smallest counterexample we found, and
``simulation/make_tarjan_bug.py`` animates it.

The optional ``trace(event, state)`` callback is used by the animation.
``event`` is ``("enter", u)``, ``("finish", u)``, ``("union", child, parent,
new_root)`` or ``("query", u, v, lca, computed)``; ``state`` holds copies of
the disjoint-set arrays and the DFS stack at that moment.
"""

from .mst import kruskal, tree_adjacency


def answer_tarjan_rank_buggy(n, edges, queries, root=1, trace=None, tree_edges=None):
    if tree_edges is None:
        tree_edges = kruskal(n, edges)
    adj = tree_adjacency(n, tree_edges)
    q_at = [[] for _ in range(n + 1)]
    for i, (a, b) in enumerate(queries):
        q_at[a].append((b, i))
        q_at[b].append((a, i))
    answers = [0] * len(queries)

    parent = list(range(n + 1))
    max_noise = [0] * (n + 1)
    ancestor = list(range(n + 1))
    rank = [0] * (n + 1)

    def find(i):
        path = []
        while parent[i] != i:
            path.append(i)
            i = parent[i]
        for y in reversed(path):
            p = parent[y]
            if p != i:
                if max_noise[p] > max_noise[y]:
                    max_noise[y] = max_noise[p]
                parent[y] = i
        return i

    def union(i, j, weight):
        ri, rj = find(i), find(j)
        if ri == rj:
            return ri
        if rank[ri] < rank[rj]:
            parent[ri] = rj
            max_noise[ri] = weight
            return rj
        if rank[ri] > rank[rj]:
            parent[rj] = ri
            max_noise[rj] = weight
            return ri
        parent[ri] = rj
        max_noise[ri] = weight
        rank[rj] += 1
        return rj

    visited = [False] * (n + 1)
    depth = [0] * (n + 1)
    path_stack = []  # noise of the edges from the root to the current vertex
    tree_parent = [0] * (n + 1)
    tree_parent[root] = -1
    up_cost = [0] * (n + 1)
    next_child = [0] * (n + 1)

    stack = [root]

    def emit(*event):
        if trace is not None:
            trace(event, {"parent": parent[:], "max_noise": max_noise[:],
                          "ancestor": ancestor[:], "visited": visited[:],
                          "stack": stack[:]})

    emit("enter", root)
    while stack:
        u = stack[-1]
        nbrs = adj[u]
        i = next_child[u]
        while i < len(nbrs) and nbrs[i][0] == tree_parent[u]:
            i += 1
        if i < len(nbrs):
            v, c = nbrs[i]
            next_child[u] = i + 1
            tree_parent[v] = u
            up_cost[v] = c
            depth[v] = depth[u] + 1
            path_stack.append(c)
            ancestor[v] = v
            stack.append(v)
            emit("enter", v)
            continue

        stack.pop()
        visited[u] = True
        emit("finish", u)
        for v, qi in q_at[u]:
            if visited[v]:
                root_v = find(v)
                lca = ancestor[root_v]
                max_v_to_lca = max_noise[v] if v != root_v else 0
                start = depth[lca]
                max_u_to_lca = max(path_stack[start:]) if start < len(path_stack) else 0
                answers[qi] = max(max_v_to_lca, max_u_to_lca)
                emit("query", u, v, lca, answers[qi])
        p = tree_parent[u]
        if p != -1:
            path_stack.pop()
            new_root = union(u, p, up_cost[u])
            ancestor[find(u)] = p
            emit("union", u, p, new_root)
    return answers
