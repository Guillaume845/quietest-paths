"""Exhaustive search for the smallest tree on which the union-by-rank Tarjan
gives a wrong answer.

Trees are enumerated by size (vertex 1 is the DFS root, vertex i > 1 hangs
below some vertex < i), noise levels in {0, 1, 2}, every query pair is tried.
We keep the first failure for the smallest n, preferring few distinct noise
values. The result is printed and written to results/counterexample.json.
"""

import itertools
import json
from pathlib import Path

from quietest_paths import answer_oracle, answer_tarjan_rank_buggy

ROOT = Path(__file__).resolve().parents[1]


def search(max_n=7, levels=(0, 1, 2)):
    for n in range(2, max_n + 1):
        for parents in itertools.product(*[range(1, i) for i in range(2, n + 1)]):
            for noise in itertools.product(levels, repeat=n - 1):
                edges = [(p, i, c) for i, p, c in zip(range(2, n + 1), parents, noise)]
                for u in range(1, n + 1):
                    for v in range(u + 1, n + 1):  # u == v is a separate, boring glitch
                        got = answer_tarjan_rank_buggy(n, edges, [(u, v)], tree_edges=edges)
                        want = answer_oracle(n, edges, [(u, v)])
                        if got != want:
                            return n, edges, (u, v), got[0], want[0]
    return None


def main():
    found = search()
    if found is None:
        print("no counterexample found")
        return
    n, edges, query, got, want = found
    print(f"n = {n}, edges = {edges}, query = {query}: rank version says {got}, truth is {want}")
    out = ROOT / "results" / "counterexample.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"n": n, "edges": edges, "query": query,
                               "computed": got, "correct": want}, indent=2))


if __name__ == "__main__":
    main()
