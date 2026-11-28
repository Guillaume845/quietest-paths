"""Disjoint-set forest (union by size, path halving), written without recursion
so that it never hits Python's recursion limit on long chains."""


class UnionFind:
    """Classic disjoint-set structure on the elements ``0 .. size - 1``."""

    __slots__ = ("parent", "size")

    def __init__(self, size):
        self.parent = list(range(size))
        self.size = [1] * size

    def find(self, x):
        parent = self.parent
        while parent[x] != x:
            parent[x] = parent[parent[x]]  # path halving
            x = parent[x]
        return x

    def union(self, x, y):
        """Merge the sets of ``x`` and ``y``. Return the new root, or -1 if
        they were already in the same set."""
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return -1
        if self.size[rx] < self.size[ry]:
            rx, ry = ry, rx
        self.parent[ry] = rx
        self.size[rx] += self.size[ry]
        return rx
