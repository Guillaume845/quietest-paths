"""Version 2: binary lifting on the spanning tree.

For every vertex u and every k we store the ancestor 2^k levels above u and
the loudest edge on the way there. A query climbs from both endpoints to
their lowest common ancestor in O(log n) jumps.

Preprocessing O(n log n), queries O(log n), and the queries can arrive online.
"""

from .mst import kruskal, root_tree


class BinaryLifting:
    def __init__(self, n, edges):
        parent, up_cost, depth, _ = root_tree(n, kruskal(n, edges))
        parent[1] = 1  # the root is its own ancestor, which keeps jumps in range
        self.depth = depth
        log = max(1, (n).bit_length())
        up = [parent]
        worst = [up_cost]
        for _ in range(1, log):
            prev_up, prev_w = up[-1], worst[-1]
            up.append([prev_up[prev_up[u]] for u in range(n + 1)])
            worst.append([
                a if a >= b else b
                for a, b in zip(prev_w, (prev_w[prev_up[u]] for u in range(n + 1)))
            ])
        self.up = up
        self.worst = worst

    def query(self, u, v):
        if u == v:
            return 0
        depth, up, worst = self.depth, self.up, self.worst
        if depth[u] < depth[v]:
            u, v = v, u
        best = 0
        diff = depth[u] - depth[v]
        k = 0
        while diff:
            if diff & 1:
                w = worst[k][u]
                if w > best:
                    best = w
                u = up[k][u]
            diff >>= 1
            k += 1
        if u == v:
            return best
        for k in range(len(up) - 1, -1, -1):
            uk, vk = up[k][u], up[k][v]
            if uk != vk:
                a, b = worst[k][u], worst[k][v]
                if a > best:
                    best = a
                if b > best:
                    best = b
                u, v = uk, vk
        a, b = worst[0][u], worst[0][v]
        return max(best, a, b)


def answer_binary_lifting(n, edges, queries):
    bl = BinaryLifting(n, edges)
    q = bl.query
    return [q(u, v) for u, v in queries]
