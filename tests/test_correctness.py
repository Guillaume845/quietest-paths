import random

import pytest

from quietest_paths import SOLVERS, answer_oracle
from quietest_paths.generate import random_instance
from quietest_paths.io import format_instance, parse_instance
from quietest_paths.krt import KRT
from quietest_paths.mst import kruskal, root_tree, tree_path

CORRECT = [name for name in SOLVERS if name != "tarjan-rank-buggy"]


def small_instances(count=250, seed=1):
    rng = random.Random(seed)
    for k in range(count):
        n = rng.randint(1, 25)
        m = rng.randint(max(n - 1, 0), 3 * n + 2)
        max_noise = rng.choice([0, 2, 5, 50, 10**9])  # many ties, or none
        family = rng.choice(["random", "random", "path", "star", "equal"])
        _, edges, queries = random_instance(n, m, 30, max_noise, seed=k, family=family)
        yield n, edges, queries


@pytest.mark.parametrize("name", CORRECT)
def test_matches_oracle(name):
    for n, edges, queries in small_instances():
        assert SOLVERS[name](n, list(edges), queries) == answer_oracle(n, edges, queries)


@pytest.mark.parametrize("name", CORRECT)
def test_medium_instances_agree(name):
    n, edges, queries = random_instance(3000, 6000, 3000, seed=7)
    assert SOLVERS[name](n, edges, queries) == SOLVERS["krt-sparse"](n, edges, queries)


@pytest.mark.parametrize("name", [n for n in CORRECT if n != "naive"])
def test_deep_tree_no_recursion_error(name):
    # a 200 000 vertex path: depth n, which killed recursive versions
    n, edges, queries = random_instance(200_000, 200_000, 2000, seed=3, family="path")
    assert SOLVERS[name](n, edges, queries) == SOLVERS["small-to-large"](n, edges, queries)


def test_example_from_problem_statement():
    data = "10 9\n1 2 11\n2 3 10\n3 4 4\n2 5 4\n1 6 12\n5 7 14\n1 8 0\n8 9 14\n4 10 4\n5\n2 9\n1 1\n2 2\n7 9\n4 9\n"
    n, edges, queries = parse_instance(data)
    expected = [14, 0, 0, 14, 14]
    for name in CORRECT:
        assert SOLVERS[name](n, edges, queries) == expected


# The smallest instance (found by exhaustive search, see benchmarks/find_counterexample.py)
# on which the Tarjan version with union by rank returns a wrong answer.
COUNTEREXAMPLE = (3, [(1, 2, 1), (2, 3, 0)], [(1, 2)])  # says 0, truth is 1


def test_rank_version_is_wrong_on_counterexample():
    n, edges, queries = COUNTEREXAMPLE
    good = answer_oracle(n, edges, queries)
    bad = SOLVERS["tarjan-rank-buggy"](n, edges, queries)
    assert bad != good


def test_rank_version_is_often_wrong():
    wrong = sum(
        SOLVERS["tarjan-rank-buggy"](n, list(e), q) != answer_oracle(n, e, q)
        for n, e, q in small_instances(100)
    )
    assert wrong > 0


def test_krt_structure():
    n, edges, _ = random_instance(500, 1500, 0, seed=4)
    krt = KRT(n, edges)
    assert krt.root == 2 * n - 1
    for x in range(n + 1, 2 * n):
        for child in (krt.left[x], krt.right[x]):
            assert krt.value[child] <= krt.value[x]  # heap order
    leaves, gaps = krt.leaf_order()
    assert sorted(leaves) == list(range(1, n + 1))
    assert len(gaps) == n - 1
    assert sorted(gaps) == sorted(c for _, _, c in kruskal(n, edges))


def test_tree_path_bottleneck_is_optimal():
    n, edges, queries = random_instance(300, 900, 200, seed=5)
    parent, up_cost, depth, _ = root_tree(n, kruskal(n, edges))
    expected = answer_oracle(n, edges, queries)
    for (u, v), best in zip(queries, expected):
        path = tree_path(parent, depth, u, v)
        assert path[0] == u and path[-1] == v
        worst = 0
        for a, b in zip(path, path[1:]):
            child = a if parent[a] == b else b
            worst = max(worst, up_cost[child])
        assert worst == best


def test_disconnected_graph_rejected():
    with pytest.raises(ValueError):
        kruskal(4, [(1, 2, 3), (3, 4, 1)])


def test_io_roundtrip():
    n, edges, queries = random_instance(50, 80, 40, seed=9)
    assert parse_instance(format_instance(n, edges, queries)) == (n, edges, queries)
