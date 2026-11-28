"""Quietest routes on the real walking network of the 5th and 6th
arrondissements, with the noise of the official strategic noise map of Paris
(Lden, 5 dB classes, see ``noise_map.py``).

Produces:
  figures/paris_route.png      one walk, three routes compared
  figures/paris_tradeoff.png   noise saved vs extra distance, over many walks
  figures/paris_islands.png    the network keeping only streets below 70 dB
  docs/data/paris.json         the graph for the interactive page
  results/paris_stats.json     the numbers quoted in the README

    python simulation/make_paris_figures.py
"""

import itertools
import json
import math
import random
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

sys.path.insert(0, str(Path(__file__).resolve().parent))
from noise_map import SOURCE, label  # noqa: E402
from paris import load_paris, nearest  # noqa: E402

from quietest_paths.routes import RoutePlanner  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CMAP = plt.get_cmap("RdYlGn_r")
NMIN, NMAX = 50, 75
BLUE, GRAY, PURPLE = "#1f5fbf", "#333333", "#9b5de5"

LANDMARKS = {
    "Panthéon": (48.8462, 2.3459),
    "Saint-Sulpice": (48.8510, 2.3348),
    "Jardin des Plantes": (48.8440, 2.3590),
    "Odéon": (48.8520, 2.3390),
    "Saint-Germain-des-Prés": (48.8539, 2.3337),
    "Val-de-Grâce": (48.8402, 2.3420),
    "Saint-Michel": (48.8533, 2.3436),
    "Arènes de Lutèce": (48.8450, 2.3530),
    "Port-Royal": (48.8398, 2.3370),
    "Institut de France": (48.8576, 2.3374),
}


def route_stats(planner, noise, path, length):
    worst = max(noise[(a, b)] for a, b in zip(path, path[1:]))
    return {"length_m": round(length, 1), "loudest_db": worst, "loudest": label(worst)}


def path_length(edges_len, path):
    return sum(edges_len[(a, b)] for a, b in zip(path, path[1:]))


def compare_with_estimates(edges):
    """How well the old street-type estimate matched the map."""
    _, _, guessed = load_paris("types")
    guess = {(u, v): c for u, v, c, _ in guessed}
    pairs = [(guess[(u, v)], c) for u, v, c, _ in edges]

    def cls(x):
        return 50 if x < 55 else min(75, int(x // 5 * 5))

    def ranks(a):
        order = sorted(range(len(a)), key=a.__getitem__)
        r, i = [0.0] * len(a), 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and a[order[j + 1]] == a[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2
            i = j + 1
        return r

    import statistics
    rx, ry = ranks([g for g, _ in pairs]), ranks([c for _, c in pairs])
    return {
        "same_class_share": round(sum(cls(g) == c for g, c in pairs) / len(pairs), 3),
        "spearman": round(statistics.correlation(rx, ry), 3),
        "share_below_55": round(sum(c < 55 for _, c in pairs) / len(pairs), 3),
    }


def main():
    n, coords, edges = load_paris()
    planner = RoutePlanner(n, edges)
    noise, length = {}, {}
    for u, v, c, ln in edges:
        noise[(u, v)] = noise[(v, u)] = c
        length[(u, v)] = length[(v, u)] = ln

    # 1. pick the most telling landmark pair
    ids = {name: nearest(coords, lon, lat) for name, (lat, lon) in LANDMARKS.items()}
    best = None
    for a, b in itertools.combinations(LANDMARKS, 2):
        u, v = ids[a], ids[b]
        short, short_len = planner.shortest_route(u, v)
        quiet, quiet_len = planner.quiet_short_route(u, v)
        saved = route_stats(planner, noise, short, short_len)["loudest_db"] - planner.bottleneck(u, v)
        detour = quiet_len / short_len
        if short_len < 1500:  # long enough to cross the map
            continue
        # share of the shortest route that the quiet route does not use, so that
        # the two routes are visibly different on the figure
        on_quiet = {frozenset(e) for e in zip(quiet, quiet[1:])}
        different = sum(length[e] for e in zip(short, short[1:]) if frozenset(e) not in on_quiet) / short_len
        score = saved + 10 * different - 20 * max(0, detour - 1.35)
        if best is None or score > best[0]:
            best = (score, a, b)
    _, name_a, name_b = best
    u, v = ids[name_a], ids[name_b]
    short, short_len = planner.shortest_route(u, v)
    quiet, quiet_len = planner.quiet_short_route(u, v)
    tree = planner.tree_route(u, v)
    tree_len = path_length(length, tree)
    routes = {
        "shortest": route_stats(planner, noise, short, short_len),
        "quietest (shortest among the quietest)": route_stats(planner, noise, quiet, quiet_len),
        "spanning tree path": route_stats(planner, noise, tree, tree_len),
    }

    lat0 = math.radians(48.85)
    fig, ax = plt.subplots(figsize=(11, 8.2), dpi=110)
    segs = [[coords[a], coords[b]] for a, b, _, _ in edges]
    cols = [CMAP((c - NMIN) / (NMAX - NMIN)) for _, _, c, _ in edges]
    ax.add_collection(LineCollection(segs, colors=cols, linewidths=1.1, alpha=0.75))

    def draw(path, **kw):
        ax.plot([coords[x][0] for x in path], [coords[x][1] for x in path], **kw)

    draw(tree, color=PURPLE, lw=2.2, ls=(0, (1, 1.2)), zorder=4,
         label=f"spanning tree path: {tree_len / 1000:.2f} km, loudest {routes['spanning tree path']['loudest']}")
    draw(short, color=GRAY, lw=3.2, ls=(0, (4, 2)), zorder=5,
         label=f"shortest: {short_len / 1000:.2f} km, loudest {routes['shortest']['loudest']}")
    draw(quiet, color=BLUE, lw=4, zorder=6, solid_capstyle="round",
         label=f"quietest, then shortest: {quiet_len / 1000:.2f} km, loudest {label(planner.bottleneck(u, v))}")
    mid_lon = sum(c[0] for c in coords[1:]) / n
    for name, x in ((name_a, u), (name_b, v)):
        east = coords[x][0] > mid_lon
        ax.scatter(*coords[x], s=140, c=BLUE, edgecolors="white", linewidths=2, zorder=8)
        ax.annotate(name, coords[x], xytext=(-10, 10) if east else (10, 10), textcoords="offset points",
                    ha="right" if east else "left", fontsize=12, weight="bold",
                    color="#111", zorder=9,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    ax.set_aspect(1 / math.cos(lat0))
    ax.autoscale()
    ax.axis("off")
    ax.legend(loc="lower left", fontsize=10.5, framealpha=0.95)
    sm = plt.cm.ScalarMappable(cmap=CMAP, norm=plt.Normalize(NMIN, NMAX))
    cb = fig.colorbar(sm, ax=ax, fraction=0.03, pad=0.01, ticks=[50, 55, 60, 65, 70, 75])
    cb.ax.set_yticklabels(["< 55", "55-60", "60-65", "65-70", "70-75", "75+"])
    cb.set_label("road noise, Lden (dB), strategic noise map 2022")
    ax.set_title("A walk across the 5th and 6th arrondissements", fontsize=15, weight="bold")
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "paris_route.png")
    plt.close(fig)

    # 2. many random walks of at least 800 m as the crow flies
    rng = random.Random(0)
    saved, detours, samples = [], [], 0
    while samples < 400:
        a, b = rng.randint(1, n), rng.randint(1, n)
        dx = (coords[a][0] - coords[b][0]) * 111_320 * math.cos(lat0)
        dy = (coords[a][1] - coords[b][1]) * 110_540
        if math.hypot(dx, dy) < 800:
            continue
        samples += 1
        s_path, s_len = planner.shortest_route(a, b)
        q_path, q_len = planner.quiet_short_route(a, b)
        saved.append(max(noise[(x, y)] for x, y in zip(s_path, s_path[1:])) - planner.bottleneck(a, b))
        detours.append(100 * (q_len / s_len - 1))

    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=110)
    groups = sorted(set(saved))
    counts = [sum(x == g for x in saved) for g in groups]
    med = [sorted(d for x, d in zip(saved, detours) if x == g)[sum(x == g for x in saved) // 2] for g in groups]
    bars = ax.bar([str(g) if g else "0" for g in groups], counts, color=BLUE, width=0.6)
    for bar, k, m in zip(bars, counts, med):
        ax.annotate(f"{k} walks\nmedian detour {m:.0f}%", (bar.get_x() + bar.get_width() / 2, k),
                    xytext=(0, 4), textcoords="offset points", ha="center", va="bottom", fontsize=10)
    ax.set_xlabel("dB avoided on the loudest street, compared with the shortest route")
    ax.set_ylabel("number of walks")
    ax.set_ylim(0, max(counts) * 1.25)
    ax.set_title("400 random walks of more than 800 m", fontsize=13)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "paris_tradeoff.png")
    plt.close(fig)

    # 3. the network cut at each noise threshold (horizontal cuts of the KRT)
    from collections import Counter

    from quietest_paths.unionfind import UnionFind

    def cut(t):
        uf = UnionFind(n + 1)
        for a, b, c, _ in edges:
            if c < t:
                uf.union(a, b)
        return uf, Counter(uf.find(x) for x in range(1, n + 1))

    islands = {}
    for t in (55, 60, 65, 70, 75):
        _, sizes = cut(t)
        islands[f"below {t} dB"] = {
            "components": len(sizes),
            "largest": sorted(sizes.values(), reverse=True)[:3],
            "share_of_connected_pairs": round(sum(k * k for k in sizes.values()) / n / n, 3),
        }
    uf, sizes = cut(70)
    big = [r for r, _ in sizes.most_common(4)]
    palette = ["#7b4fa0", "#c08a1e", "#2a9d8f", "#d1495b"]
    fig, ax = plt.subplots(figsize=(10, 7.6), dpi=110)
    loud = [[coords[a], coords[b]] for a, b, c, _ in edges if c >= 70]
    ax.add_collection(LineCollection(loud, colors="#e3e3e3", linewidths=1.0))
    for k, r in enumerate(big):
        segs = [[coords[a], coords[b]] for a, b, c, _ in edges if c < 70 and uf.find(a) == r]
        ax.add_collection(LineCollection(segs, colors=palette[k], linewidths=1.3))
    other = [[coords[a], coords[b]] for a, b, c, _ in edges if c < 70 and uf.find(a) not in big]
    ax.add_collection(LineCollection(other, colors="#9a9a9a", linewidths=0.9))
    ax.set_aspect(1 / math.cos(lat0))
    ax.autoscale()
    ax.axis("off")
    share = islands["below 70 dB"]["share_of_connected_pairs"]
    ax.set_title(f"Keeping only streets below 70 dB: the area falls apart\n"
                 f"(the four largest pieces in colour; only {100 * share:.0f}% of pairs of points stay connected)",
                 fontsize=12.5)
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "paris_islands.png")
    plt.close(fig)

    detours_sorted = sorted(detours)
    stats = {
        "noise_source": SOURCE,
        "graph": {"intersections": n, "segments": len(edges)},
        "street_type_estimate_vs_map": compare_with_estimates(edges),
        "example": {"from": name_a, "to": name_b, "routes": routes},
        "islands": islands,
        "random_walks": {
            "count": samples,
            "share_quieter": round(sum(s > 0 for s in saved) / samples, 3),
            "median_db_saved": sorted(saved)[samples // 2],
            "median_extra_distance_pct": round(detours_sorted[samples // 2], 1),
            "p90_extra_distance_pct": round(detours_sorted[int(0.9 * samples)], 1),
        },
    }
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "paris_stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")

    # 4. data for the interactive page
    out = ROOT / "docs" / "data"
    out.mkdir(parents=True, exist_ok=True)
    (out / "paris.json").write_text(json.dumps(ensure_ascii=False, obj={
        "n": n, "coords": coords[1:], "edges": edges,
        "landmarks": {name: ids[name] for name in LANDMARKS},
    }, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
