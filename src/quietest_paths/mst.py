"""Kruskal's algorithm and small tree utilities.

Conventions used everywhere in the package:
  * vertices are numbered ``1 .. n`` (as in the input format), index 0 is unused;
  * an edge is a tuple ``(u, v, c)`` where ``c`` is its noise level;
  * a query is a pair ``(u, v)``; the answer for ``u == v`` is 0.
"""

from .unionfind import UnionFind


def kruskal_trace(n, edges):
    """Run Kruskal and yield ``(u, v, c, accepted)`` for every edge examined,
    in the order Kruskal looks at them. Stops once the tree is complete.

    The animation replays this exact sequence, which is why it is a generator
    rather than being buried inside :func:`kruskal`.
    """
    uf = UnionFind(n + 1)
    taken = 0
    for u, v, c in sorted(edges, key=lambda e: e[2]):
        accepted = uf.union(u, v) != -1
        yield u, v, c, accepted
        if accepted:
            taken += 1
            if taken == n - 1:
                return


def kruskal(n, edges):
    """Return the edges of a minimum spanning tree, sorted by noise.

    Raises ``ValueError`` if the graph is not connected, since every query
    must have an answer.
    """
    mst = [(u, v, c) for u, v, c, ok in kruskal_trace(n, edges) if ok]
    if len(mst) != n - 1 and n > 0:
        raise ValueError("the graph is not connected")
    return mst


def tree_adjacency(n, tree_edges):
    """Adjacency lists ``adj[u] = [(v, c), ...]`` of an undirected forest."""
    adj = [[] for _ in range(n + 1)]
    for u, v, c in tree_edges:
        adj[u].append((v, c))
        adj[v].append((u, c))
    return adj


def root_tree(n, tree_edges, root=1):
    """Root a spanning tree at ``root`` with an iterative DFS.

    Returns ``(parent, up_cost, depth, order)`` where ``up_cost[u]`` is the
    noise of the edge from ``u`` to its parent, and ``order`` lists the
    vertices in DFS preorder (parents always before their children).
    """
    adj = tree_adjacency(n, tree_edges)
    parent = [0] * (n + 1)
    up_cost = [0] * (n + 1)
    depth = [0] * (n + 1)
    parent[root] = -1
    order = []
    stack = [root]
    while stack:
        u = stack.pop()
        order.append(u)
        for v, c in adj[u]:
            if v != parent[u]:
                parent[v] = u
                up_cost[v] = c
                depth[v] = depth[u] + 1
                stack.append(v)
    return parent, up_cost, depth, order


def tree_path(parent, depth, u, v):
    """Vertices of the unique ``u``-``v`` path in a rooted tree."""
    left, right = [u], [v]
    while depth[u] > depth[v]:
        u = parent[u]
        left.append(u)
    while depth[v] > depth[u]:
        v = parent[v]
        right.append(v)
    while u != v:
        u, v = parent[u], parent[v]
        left.append(u)
        right.append(v)
    right.pop()  # the meeting vertex is already at the end of ``left``
    return left + right[::-1]
