"""Time every solver on the official instances (if present), on random
instances of growing size, and on adversarial families.

Each run happens in its own process with a 30 second limit, like the original
rules. The time excludes reading the input. Correctness is checked by
comparing a checksum of the answers with the KRT + sparse table solver.

    python benchmarks/run_benchmarks.py            # everything
    python benchmarks/run_benchmarks.py official   # one part only
"""

import csv
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKER = Path(__file__).with_name("_worker.py")
RESULTS = ROOT / "results"
LIMIT = 30.0
ALGOS = ["naive", "binary-lifting", "tarjan", "tarjan-rank-buggy",
         "krt-tarjan", "small-to-large", "krt-sparse"]
REFERENCE = "krt-sparse"


def run(algo, *args):
    try:
        out = subprocess.run([sys.executable, str(WORKER), algo, *map(str, args)],
                             capture_output=True, text=True, timeout=LIMIT + 15)
    except subprocess.TimeoutExpired:
        return None, None
    if out.returncode != 0:
        print(out.stderr[-500:], file=sys.stderr)
        return None, "crash"
    t, digest = out.stdout.split()
    t = float(t)
    return (t, digest) if t <= LIMIT else (None, None)


def sweep(name, cases, algos=ALGOS):
    """cases: list of (label, worker args). Writes results/<name>.csv one row
    at a time, so that an interrupted run keeps what it measured."""
    RESULTS.mkdir(exist_ok=True)
    f = open(RESULTS / f"{name}.csv", "w", newline="")
    w = csv.DictWriter(f, fieldnames=["case", "algo", "seconds", "correct"])
    w.writeheader()
    for label, args in cases:
        ref_t, ref_digest = run(REFERENCE, *args)
        for algo in algos:
            t, digest = (ref_t, ref_digest) if algo == REFERENCE else run(algo, *args)
            ok = "" if digest is None else str(digest == ref_digest)
            w.writerow({"case": label, "algo": algo,
                        "seconds": "" if t is None else f"{t:.3f}", "correct": ok})
            f.flush()
            print(f"{name:12s} {label:28s} {algo:18s} "
                  f"{'N/A' if t is None else f'{t:7.2f}s'}  {ok}", flush=True)
    f.close()


def official():
    files = sorted((ROOT / "data" / "official").glob("itineraries.*.in"),
                   key=lambda p: int(p.name.split(".")[1]))
    if not files:
        print("no official instances in data/official, using look-alikes")
        sizes = [(10, 9, 5), (20, 100, 140), (10**5, 10**5, 10**5), (10**5, 2 * 10**5, 5 * 10**5),
                 (10**5, 3 * 10**5, 5 * 10**5)] + [(2 * 10**5, 3 * 10**5, 5 * 10**5)] * 5
        cases = [(f"generated {i}", ("gen", "random", n, m, q, i)) for i, (n, m, q) in enumerate(sizes)]
    else:
        cases = [(f"test {p.name.split('.')[1]}", ("file", p)) for p in files]
    sweep("official", cases)


def scaling():
    cases = []
    for n in [1000, 2000, 5000, 10_000, 20_000, 50_000, 100_000, 200_000]:
        cases.append((f"n={n}", ("gen", "random", n, 3 * n // 2, 5 * n // 2, 1)))
    sweep("scaling", cases)


def adversarial():
    # for "path" and "star" the graph *is* the tree (m = n - 1), so the spanning
    # tree really has depth n - 1 (path) or 1 (star)
    n, m, q = 200_000, 300_000, 500_000
    cases = [(family, ("gen", family, n, n - 1 if family in ("path", "star") else m, q, 2))
             for family in ["random", "path", "star", "equal"]]
    sweep("adversarial", cases)


def main():
    parts = sys.argv[1:] or ["official", "scaling", "adversarial"]
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "machine.txt").write_text(
        f"{platform.processor()} | {platform.system()} {platform.release()} | Python {platform.python_version()}\n")
    for part in parts:
        globals()[part]()


if __name__ == "__main__":
    main()
