"""Run one solver once and print the solving time (parsing excluded) and a
checksum of the answers. Called in a subprocess so that a timeout can kill it.

    python _worker.py ALGO file PATH
    python _worker.py ALGO gen FAMILY N M Q SEED
"""

import hashlib
import sys
import time

from quietest_paths import SOLVERS
from quietest_paths.generate import random_instance
from quietest_paths.io import read_instance


def main():
    algo, kind = sys.argv[1], sys.argv[2]
    if kind == "file":
        n, edges, queries = read_instance(sys.argv[3])
    else:
        family, n, m, q, seed = sys.argv[3], *map(int, sys.argv[4:8])
        n, edges, queries = random_instance(n, m, q, seed=seed, family=family)
    start = time.perf_counter()
    answers = SOLVERS[algo](n, edges, queries)
    elapsed = time.perf_counter() - start
    digest = hashlib.sha1(" ".join(map(str, answers)).encode()).hexdigest()[:12]
    print(f"{elapsed:.4f} {digest}")


if __name__ == "__main__":
    main()
