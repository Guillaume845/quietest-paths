"""Turn results/*.csv and results/paris_stats.json into the small LaTeX files
included by report/latex/report.tex, then compile the PDF if latexmk exists.

    python report/make_tables.py
"""

import csv
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LATEX = ROOT / "report" / "latex"
ORDER = [("naive", "tree walk"),
         ("binary-lifting", "binary lifting"),
         ("tarjan", "offline Tarjan"),
         ("krt-tarjan", "KRT + Tarjan"),
         ("small-to-large", "small-to-large"),
         ("krt-sparse", "KRT + sparse table"),
         ("tarjan-rank-buggy", "union by rank")]


def table(name, caption, label):
    rows = list(csv.DictReader(open(ROOT / "results" / f"{name}.csv")))
    cases = list(dict.fromkeys(r["case"] for r in rows))
    get = {(r["case"], r["algo"]): r for r in rows}
    out = ["\\begin{table}[t]\\centering\\small",
           "\\begin{tabular}{l" + "r" * len(cases) + "}", "\\toprule",
           " & " + " & ".join(c.replace("test ", "") for c in cases) + " \\\\", "\\midrule"]
    for key, label_algo in ORDER:
        if key == "tarjan-rank-buggy":
            out.append("\\midrule")
        cells = []
        for c in cases:
            r = get.get((c, key))
            if r is None or not r["seconds"]:
                cells.append("N/A")
            else:
                cell = f"{float(r['seconds']):.2f}"
                cells.append(cell + ("$^\\ast$" if r["correct"] == "False" else ""))
        out.append(label_algo + " & " + " & ".join(cells) + " \\\\")
    out += ["\\bottomrule", "\\end{tabular}",
            f"\\caption{{{caption} $^\\ast$: wrong answers. The last row does not work, see \\cref{{sec:first}}.}}\\label{{{label}}}", "\\end{table}"]
    return "\n".join(out) + "\n"


def main():
    parts = [table("official", "Solving time in seconds on the official instances 0 to 9 (N/A: over 30 s).", "tab:official"),
             table("adversarial", "Solving time in seconds for $n=2\\cdot10^5$, $q=5\\cdot10^5$, and $m=3\\cdot10^5$ (random, equal) or $m=n-1$ (path, star: the graph is the tree).", "tab:adv")]
    (LATEX / "results_table.tex").write_text("\n".join(parts), encoding="utf-8")

    s = json.loads((ROOT / "results" / "paris_stats.json").read_text(encoding="utf-8"))
    g, ex, rw = s["graph"], s["example"], s["random_walks"]
    (LATEX / "paris_size.tex").write_text(
        f"{g['intersections']} intersections, {g['segments']} street segments", encoding="utf-8")
    r = ex["routes"]
    short, quiet, tree = r["shortest"], r["quietest (shortest among the quietest)"], r["spanning tree path"]
    cmp_, isl = s["street_type_estimate_vs_map"], s["islands"]

    def place(name):
        # "the Pantheon", but "Saint-Michel"
        return name if name.startswith(("Saint", "Port")) else "the " + name

    def cls(x):
        return x["loudest"].replace(" dB", "~dB")

    text = (
        f"Before using the map, I had guessed a level from the type of each street (primary road, residential "
        f"street, path in a garden, and so on); those guesses fall in the same class as the map for only "
        f"{100 * cmp_['same_class_share']:.0f}\\% of the segments (Spearman correlation "
        f"{cmp_['spearman']:.2f}).\n\n"
        f"From {place(ex['from'])} to {place(ex['to'])} (\\cref{{fig:paris}}), the shortest route is {short['length_m']/1000:.2f}~km "
        f"long, follows the quays and reaches the class {cls(short)}. The quietest route goes through the 6th "
        f"arrondissement and stays in the class {cls(quiet)}, for "
        f"{quiet['length_m']/1000:.2f}~km; the raw spanning tree path has the same loudest class but is "
        f"{tree['length_m']/1000:.2f}~km long.\n\n"
        f"Such examples are the exception. Over {rw['count']} random walks longer than 800~m, the "
        f"quietest route is in a lower class than the shortest one in only {100*rw['share_quieter']:.0f}\\% of "
        f"the cases, always by one class, with a median detour of {rw['median_extra_distance_pct']:.0f}\\% over all "
        f"walks. The reconstruction tree explains why. Cutting it at a threshold $t$ gives the components of "
        f"$G_{{<t}}$: below 70~dB there are {isl['below 70 dB']['components']} of them and only "
        f"{100*isl['below 70 dB']['share_of_connected_pairs']:.0f}\\% of the pairs of intersections are connected, "
        f"while below 75~dB {100*isl['below 75 dB']['share_of_connected_pairs']:.0f}\\% are "
        f"(\\cref{{fig:islands}}). The boulevards and the quays cut the area into islands, so almost every long walk "
        f"has to cross or follow a 70-75~dB axis, and the minimax criterion cannot distinguish crossing it once "
        f"from walking along it.\n")
    (LATEX / "paris_stats.tex").write_text(text, encoding="utf-8")
    print("tables written")

    if shutil.which("latexmk"):
        subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-quiet", "report.tex"],
                       cwd=LATEX, check=True)
        shutil.copy(LATEX / "report.pdf", ROOT / "report" / "quietest_paths.pdf")
        subprocess.run(["latexmk", "-c"], cwd=LATEX)
        print("report/quietest_paths.pdf written")


if __name__ == "__main__":
    main()
