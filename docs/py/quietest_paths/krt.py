"""Kruskal reconstruction tree (KRT).

Run Kruskal, but every time an edge of noise c joins two components, create a
new node with value c whose two children are the nodes that currently stand
for those components. The n vertices are the leaves, the n - 1 internal nodes
are the tree edges, and values never decrease going up (Kruskal sees the
edges in sorted order).

Key fact: for two vertices u and v, the loudest edge on their quietest route
is the value of LCA(u, v) in the KRT. The LCA is the node created at the
exact moment u and v first ended up in the same component, and that moment is
the smallest noise threshold at which they are connected. The bottleneck
problem has become a plain LCA problem.

Two ways to finish the job are implemented:
  * :func:`answer_krt_tarjan`: Tarjan's offline LCA on the KRT with a textbook
    disjoint-set forest (rank is harmless here since we only need the LCA),
    so O((n + q) alpha(n)) after sorting.
  * :class:`KRTOracle`: list the leaves in in-order. Between two consecutive
    leaves sits exactly one internal node, their LCA. For any two leaves the
    LCA is the highest internal node between them, so the answer is a range
    maximum over n - 1 numbers. A sparse table answers it in O(1), online.
"""

from .unionfind import UnionFind


class KRT:
    """The reconstruction tree itself.

    Nodes ``1 .. n`` are leaves, ``n + 1 .. 2n - 1`` are internal. Index 0 is
    unused. ``merges`` records, in creation order, ``(u, v, c, node)`` where
    (u, v) is the graph edge that created ``node``.
    """

    def __init__(self, n, edges):
        size = 2 * n
        self.n = n
        self.left = [0] * size
        self.right = [0] * size
        self.value = [0] * size
        self.merges = []
        uf = UnionFind(n + 1)
        top = list(range(n + 1))  # top[root of a set] = KRT node standing for it
        node = n
        for u, v, c in sorted(edges, key=lambda e: e[2]):
            ru, rv = uf.find(u), uf.find(v)
            if ru == rv:
                continue
            node += 1
            self.left[node] = top[ru]
            self.right[node] = top[rv]
            self.value[node] = c
            self.merges.append((u, v, c, node))
            top[uf.union(ru, rv)] = node
            if node == 2 * n - 1:
                break
        if n > 1 and node != 2 * n - 1:
            raise ValueError("the graph is not connected")
        self.root = node if n > 1 else 1

    def leaf_order(self):
        """Leaves in in-order, and the value of the internal node between
        each pair of consecutive leaves."""
        n, left, right, value = self.n, self.left, self.right, self.value
        leaves, gaps = [], []
        stack, x = [], self.root
        while stack or x:
            while x:
                stack.append(x)
                x = left[x] if x > n else 0
            x = stack.pop()
            if x <= n:
                leaves.append(x)
                x = 0
            else:
                gaps.append(value[x])
                x = right[x]
        return leaves, gaps


def answer_krt_tarjan(n, edges, queries):
    krt = KRT(n, edges)
    left, right, value = krt.left, krt.right, krt.value

    q_at = [[] for _ in range(n + 1)]
    for i, (a, b) in enumerate(queries):
        if a != b:
            q_at[a].append((b, i))
            q_at[b].append((a, i))
    answers = [0] * len(queries)

    uf = UnionFind(2 * n)
    ancestor = list(range(2 * n))
    finished = [False] * (n + 1)

    # Iterative DFS. A tuple (x, child) on the stack means "child's subtree is
    # finished: merge it into x", which must happen right away (before the
    # next sibling is explored) for Tarjan's invariant to hold.
    stack = [krt.root]
    while stack:
        x = stack.pop()
        if x.__class__ is tuple:
            x, child = x
            uf.union(x, child)
            ancestor[uf.find(x)] = x
            continue
        if x > n:
            stack.append((x, right[x]))
            stack.append(right[x])
            stack.append((x, left[x]))
            stack.append(left[x])
            continue
        finished[x] = True
        for other, qi in q_at[x]:
            if finished[other]:
                answers[qi] = value[ancestor[uf.find(other)]]
    return answers


class KRTOracle:
    """Online quietest-route oracle: O(n log n) preprocessing, O(1) query."""

    def __init__(self, n, edges):
        self.krt = KRT(n, edges)
        leaves, gaps = self.krt.leaf_order()
        self.pos = [0] * (n + 1)
        for i, leaf in enumerate(leaves):
            self.pos[leaf] = i
        table = [gaps]
        span = 1
        while 2 * span <= len(gaps):
            prev = table[-1]
            table.append([
                a if a >= b else b
                for a, b in zip(prev, prev[span:])
            ])
            span *= 2
        self.table = table

    def query(self, u, v):
        if u == v:
            return 0
        i, j = self.pos[u], self.pos[v]
        if i > j:
            i, j = j, i
        k = (j - i).bit_length() - 1
        row = self.table[k]
        a, b = row[i], row[j - (1 << k)]
        return a if a >= b else b


def answer_krt_sparse(n, edges, queries):
    oracle = KRTOracle(n, edges)
    q = oracle.query
    return [q(u, v) for u, v in queries]
