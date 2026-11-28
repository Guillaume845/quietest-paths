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
ORDER = [("naive", "v1 naive walk", "$O(n)$ per query"),
         ("binary-lifting", "v2 binary lifting", "$O(n\\log n)$ / $O(\\log n)$"),
         ("tarjan", "v3 Tarjan, fixed", "near linear, offline"),
         ("tarjan-rank-buggy", "v3 Tarjan + rank", "wrong answers"),
         ("krt-tarjan", "KRT + Tarjan", "$O((n+q)\\alpha(n))$, offline"),
         ("small-to-large", "small-to-large", "$O(q\\log q)$, offline"),
         ("krt-sparse", "KRT + sparse table", "$O(n\\log n)$ / $O(1)$, online")]


def table(name, caption, label):
    rows = list(csv.DictReader(open(ROOT / "results" / f"{name}.csv")))
    cases = list(dict.fromkeys(r["case"] for r in rows))
    get = {(r["case"], r["algo"]): r for r in rows}
    out = ["\\begin{table}[t]\\centering\\small",
           "\\begin{tabular}{l" + "r" * len(cases) + "}", "\\toprule",
           " & " + " & ".join(c.replace("test ", "") for c in cases) + " \\\\", "\\midrule"]
    for key, label_algo, _ in ORDER:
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
            f"\\caption{{{caption} $^\\ast$: wrong answers.}}\\label{{{label}}}", "\\end{table}"]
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
    text = (
        f"From {ex['from']} to {ex['to']}, the shortest route is {short['length_m']/1000:.2f} km long and its loudest "
        f"street is at {short['loudest_db']} dB. The quietest route never goes above {quiet['loudest_db']} dB, "
        f"for {quiet['length_m']/1000:.2f} km; the raw spanning tree path has the same loudest street but is "
        f"{tree['length_m']/1000:.2f} km long.\n\n"
        f"Over {rw['count']} random walks longer than 800 m, the quietest route is strictly quieter than the "
        f"shortest one in {100*rw['share_quieter']:.0f}\\% of the cases, by a median of {rw['median_db_saved']} dB on "
        f"the loudest street. The price is high: a median of {rw['median_extra_distance_pct']:.0f}\\% extra "
        f"distance, and {rw['p90_extra_distance_pct']:.0f}\\% for the 10\\% worst cases. Minimax is a blunt criterion.\n")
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
