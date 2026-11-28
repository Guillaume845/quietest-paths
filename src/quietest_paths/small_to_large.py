"""Answer the queries *while* Kruskal runs, without building any tree.

Each component keeps the list of queries that have exactly one endpoint inside
it and are still unanswered. When Kruskal joins two components with an edge
of noise c, every query that goes from one to the other is answered with c:
c is the first threshold at which its endpoints are connected. All other
pending queries are moved to the merged component.

To move few queries we always walk the shorter list and append its survivors
to the longer one (small-to-large). A query can only be moved when its list
at least doubles, so each one moves O(log q) times: O(m log m + q log q)
overall, with nothing but lists and a disjoint-set forest.
"""

from .unionfind import UnionFind


def answer_small_to_large(n, edges, queries):
    answers = [0] * len(queries)
    pending = [[] for _ in range(n + 1)]
    for i, (a, b) in enumerate(queries):
        if a != b:
            pending[a].append(i)
            pending[b].append(i)
    done = [False] * len(queries)

    uf = UnionFind(n + 1)
    find = uf.find
    merged = 0
    for u, v, c in sorted(edges, key=lambda e: e[2]):
        ru, rv = find(u), find(v)
        if ru == rv:
            continue
        small, large = (ru, rv) if len(pending[ru]) <= len(pending[rv]) else (rv, ru)
        keep = pending[large]
        for qi in pending[small]:
            if done[qi]:
                continue
            a, b = queries[qi]
            other = b if find(a) == small else a
            if find(other) == large:
                answers[qi] = c
                done[qi] = True
            else:
                keep.append(qi)
        pending[small] = []
        new_root = uf.union(ru, rv)
        if new_root != large:
            pending[new_root], pending[large] = keep, []
        merged += 1
        if merged == n - 1:
            break
    return answers
