"""Quietest routes in a noisy city: minimax paths through spanning trees.

Every solver has the signature ``solver(n, edges, queries) -> answers``.
"""

from .binary_lifting import BinaryLifting, answer_binary_lifting
from .krt import KRT, KRTOracle, answer_krt_sparse, answer_krt_tarjan
from .naive import answer_naive
from .oracle import answer_oracle
from .small_to_large import answer_small_to_large
from .tarjan import answer_tarjan
from .tarjan_rank_buggy import answer_tarjan_rank_buggy

SOLVERS = {
    "naive": answer_naive,
    "binary-lifting": answer_binary_lifting,
    "tarjan": answer_tarjan,
    "krt-tarjan": answer_krt_tarjan,
    "krt-sparse": answer_krt_sparse,
    "small-to-large": answer_small_to_large,
    "tarjan-rank-buggy": answer_tarjan_rank_buggy,
}

__all__ = [
    "SOLVERS",
    "KRT",
    "KRTOracle",
    "BinaryLifting",
    "answer_oracle",
    *[f.__name__ for f in SOLVERS.values()],
]
