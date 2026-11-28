"""Regenerate every number, figure and animation of the README, then the PDF.

    python reproduce.py            # everything (about 40 minutes on a laptop)
    python reproduce.py --quick    # skip the benchmarks, reuse results/*.csv
"""

import subprocess
import sys

STEPS = [
    ("benchmarks", ["benchmarks/run_benchmarks.py"]),
    ("figures", ["benchmarks/plot_benchmarks.py"]),
    ("counterexample", ["benchmarks/find_counterexample.py"]),
    ("main animation", ["simulation/make_animation.py"]),
    ("bug animation", ["simulation/make_tarjan_bug.py"]),
    ("Paris", ["simulation/make_paris_figures.py"]),
    ("web page", ["docs/sync_package.py"]),
    ("report", ["report/make_tables.py"]),
]

for name, cmd in STEPS:
    if "--quick" in sys.argv and name == "benchmarks":
        continue
    print(f"== {name}", flush=True)
    subprocess.run([sys.executable, *cmd], check=True)
