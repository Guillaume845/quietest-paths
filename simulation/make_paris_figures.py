"""Quietest routes on the real walking network of the 5th and 6th
arrondissements (noise guessed from street types, see ``paris.py``).

Produces:
  figures/paris_route.png      one walk, three routes compared
  figures/paris_tradeoff.png   noise saved vs extra distance, over many walks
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
from paris import load_paris, nearest  # noqa: E402

from quietest_paths.routes import RoutePlanner  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CMAP = plt.get_cmap("RdYlGn_r")
NMIN, NMAX = 40, 76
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
    return {"length_m": round(length), "loudest_db": worst}


def path_length(edges_len, path):
    return sum(edges_len[(a, b)] for a, b in zip(path, path[1:]))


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
        score = saved - 20 * max(0, detour - 1.35)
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
         label=f"spanning tree path: {tree_len / 1000:.2f} km, loudest {routes['spanning tree path']['loudest_db']} dB")
    draw(short, color=GRAY, lw=3.2, ls=(0, (4, 2)), zorder=5,
         label=f"shortest: {short_len / 1000:.2f} km, loudest {routes['shortest']['loudest_db']} dB")
    draw(quiet, color=BLUE, lw=4, zorder=6, solid_capstyle="round",
         label=f"quietest, then shortest: {quiet_len / 1000:.2f} km, loudest {planner.bottleneck(u, v)} dB")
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
    cb = fig.colorbar(sm, ax=ax, fraction=0.03, pad=0.01)
    cb.set_label("estimated noise from street type (dB)")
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

    fig, ax = plt.subplots(figsize=(7.5, 5), dpi=110)
    jitter = random.Random(1)
    ax.scatter([d for d in detours], [s + jitter.uniform(-0.3, 0.3) for s in saved],
               s=16, alpha=0.55, c=BLUE, edgecolors="none")
    ax.set_xlabel("extra distance of the quiet route (%)")
    ax.set_ylabel("loudest street avoided (dB less than on the shortest route)")
    ax.set_title("400 random walks of more than 800 m", fontsize=13)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "paris_tradeoff.png")
    plt.close(fig)

    detours_sorted = sorted(detours)
    stats = {
        "graph": {"intersections": n, "segments": len(edges)},
        "example": {"from": name_a, "to": name_b, "routes": routes},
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

    # 3. data for the interactive page
    out = ROOT / "docs" / "data"
    out.mkdir(parents=True, exist_ok=True)
    (out / "paris.json").write_text(json.dumps(ensure_ascii=False, obj={
        "n": n, "coords": coords[1:], "edges": edges,
        "landmarks": {name: ids[name] for name in LANDMARKS},
    }, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
