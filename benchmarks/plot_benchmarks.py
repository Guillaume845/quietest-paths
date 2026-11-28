"""Figures and a markdown table from the CSV files in results/.

    python benchmarks/plot_benchmarks.py
"""

import csv
import math
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
RESULTS, FIGURES = ROOT / "results", ROOT / "figures"
LIMIT = 30.0

LABELS = {
    "naive": "tree walk",
    "binary-lifting": "binary lifting",
    "tarjan": "offline Tarjan",
    "krt-tarjan": "KRT + Tarjan",
    "small-to-large": "small-to-large",
    "krt-sparse": "KRT + sparse table",
    "tarjan-rank-buggy": "first version, union by rank (wrong)",
}
COLOURS = {
    "naive": "#9e9e9e", "binary-lifting": "#e9a03b", "tarjan": "#5c9e5c",
    "tarjan-rank-buggy": "#d62828", "krt-tarjan": "#6a4c93", "small-to-large": "#2a9d8f",
    "krt-sparse": "#1f5fbf",
}


def load(name):
    path = RESULTS / f"{name}.csv"
    if not path.exists():
        return None
    table = defaultdict(dict)
    cases = []
    with open(path) as f:
        for row in csv.DictReader(f):
            if row["case"] not in cases:
                cases.append(row["case"])
            t = float(row["seconds"]) if row["seconds"] else None
            table[row["case"]][row["algo"]] = (t, row["correct"])
    return cases, table


def bars(name, title, out):
    data = load(name)
    if data is None:
        return
    cases, table = data
    algos = list(LABELS)
    fig, ax = plt.subplots(figsize=(12, 4.8), dpi=110)
    width = 0.8 / len(algos)
    for k, algo in enumerate(algos):
        xs, hs, hatch = [], [], []
        for i, case in enumerate(cases):
            t, _ = table[case].get(algo, (None, ""))
            xs.append(i + (k - len(algos) / 2 + 0.5) * width)
            hs.append(LIMIT if t is None else t)
            hatch.append(t is None)
        for x, h, over in zip(xs, hs, hatch):
            ax.bar(x, h, width, color=COLOURS[algo], alpha=0.35 if over else 1,
                   hatch="///" if over else None, edgecolor="white" if not over else COLOURS[algo],
                   linewidth=0)
    handles = [Patch(facecolor=COLOURS[a], label=LABELS[a]) for a in algos]
    handles.append(Patch(facecolor="#ddd", hatch="///", edgecolor="#999", label="over 30 s (N/A)"))
    ax.axhline(LIMIT, color="#555", lw=0.8, ls="--")
    ax.set_xticks(range(len(cases)))
    ax.set_xticklabels(cases)
    ax.set_ylabel("solving time (s)")
    ax.set_title(title)
    ax.legend(handles=handles, ncol=4, fontsize=9, loc="upper left", framealpha=0.95)
    ax.set_ylim(0, LIMIT * 1.25)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIGURES / out)
    plt.close(fig)


def scaling():
    data = load("scaling")
    if data is None:
        return
    cases, table = data
    ns = [int(c.split("=")[1]) for c in cases]
    fig, ax = plt.subplots(figsize=(7.5, 5.2), dpi=110)
    for algo in LABELS:
        pts = [(n, table[c][algo][0]) for n, c in zip(ns, cases)
               if algo in table[c] and table[c][algo][0] and table[c][algo][0] > 0.004]
        if len(pts) < 2:
            continue
        x, y = zip(*pts)
        k = len(pts) // 2  # slope on the upper half of the range
        slope = (math.log(y[-1]) - math.log(y[k])) / (math.log(x[-1]) - math.log(x[k]))
        ax.loglog(x, y, "o-", color=COLOURS[algo], label=f"{LABELS[algo]} (slope {slope:.2f})",
                  lw=1.8, ms=4)
    ax.axhline(LIMIT, color="#555", lw=0.8, ls="--")
    ax.set_xlabel("number of vertices n   (m = 1.5 n edges, q = 2.5 n queries)")
    ax.set_ylabel("solving time (s)")
    ax.set_title("How the running time grows")
    ax.grid(which="both", alpha=0.25)
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIGURES / "scaling.png")
    plt.close(fig)


def markdown(name):
    data = load(name)
    if data is None:
        return ""
    cases, table = data
    head = "| | " + " | ".join(cases) + " |\n|---|" + "---|" * len(cases) + "\n"
    rows = []
    for algo in LABELS:
        cells = []
        for c in cases:
            t, ok = table[c].get(algo, (None, ""))
            cell = "N/A" if t is None else f"{t:.2f}"
            if ok == "False":
                cell += " (wrong)"
            cells.append(cell)
        rows.append(f"| {LABELS[algo]} | " + " | ".join(cells) + " |")
    return head + "\n".join(rows) + "\n"


def main():
    FIGURES.mkdir(exist_ok=True)
    bars("official", "The ten official instances (n up to 200 000, q up to 500 000)", "runtime_official.png")
    bars("adversarial", "n = 200 000, q = 500 000: random graph, a path, a star, all noises equal", "adversarial.png")
    scaling()
    text = ""
    for name in ("official", "adversarial", "scaling"):
        md = markdown(name)
        if md:
            text += f"### {name}\n\n{md}\n"
    (RESULTS / "tables.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
