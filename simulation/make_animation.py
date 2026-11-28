"""Main animation: Kruskal builds the spanning tree of a small city while the
Kruskal reconstruction tree grows next to it, then two queries are answered.

Everything drawn comes from the package: the order of the streets is
``kruskal_trace``, the tree on the right is ``KRT``, the routes come from
``RoutePlanner``. Run from the repository root:

    python simulation/make_animation.py            # writes figures/kruskal_krt.gif
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.collections import LineCollection

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import W, make_city  # noqa: E402

from quietest_paths.krt import KRT  # noqa: E402
from quietest_paths.mst import kruskal_trace  # noqa: E402
from quietest_paths.routes import RoutePlanner  # noqa: E402
from quietest_paths.unionfind import UnionFind  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CMAP = plt.get_cmap("RdYlGn_r")
NMIN, NMAX = 36, 86
QUIET_BLUE = "#1f5fbf"
SHORT_GRAY = "#444444"
PALETTE = ["#7b4fa0", "#2a9d8f", "#e76f51", "#457b9d", "#c08a1e", "#b5507a",
           "#5c7c2f", "#8d6e63", "#3d5a80", "#d1495b", "#00798c", "#6a4c93"]
LEAF_Y = 32


def noise_color(c):
    return CMAP((c - NMIN) / (NMAX - NMIN))


def replay_components(n, trace):
    """For every step of the trace, a colour per vertex (None = singleton)."""
    uf = UnionFind(n + 1)
    colour_of_root = {}
    next_colour = 0
    states = []
    for u, v, c, ok in trace:
        if ok:
            ru, rv = uf.find(u), uf.find(v)
            cu, cv = colour_of_root.pop(ru, None), colour_of_root.pop(rv, None)
            su, sv = uf.size[ru], uf.size[rv]
            if cu is None and cv is None:
                col = PALETTE[next_colour % len(PALETTE)]
                next_colour += 1
            elif cu is None:
                col = cv
            elif cv is None:
                col = cu
            else:
                col = cu if su >= sv else cv
            colour_of_root[uf.union(ru, rv)] = col
        states.append([colour_of_root.get(uf.find(x)) if uf.size[uf.find(x)] > 1 else None
                       for x in range(n + 1)])
    return states


def krt_layout(krt):
    leaves, _ = krt.leaf_order()
    x = {leaf: float(i) for i, leaf in enumerate(leaves)}
    y = {leaf: LEAF_Y for leaf in leaves}
    for _, _, c, node in krt.merges:
        a, b = krt.left[node], krt.right[node]
        x[node] = (x[a] + x[b]) / 2
        y[node] = c
    return x, y


def elbow(xc, yc, xp, yp):
    return [[(xc, yc), (xc, yp)], [(xc, yp), (xp, yp)]]


def pick_queries(n, planner, pos, k=2):
    """Pairs far apart where the shortest route is much louder than needed."""
    corners = [1, W, n - W + 1, n, 1 + W * 3, W * 4]
    best = []
    for u in corners:
        for v in range(1, n + 1):
            du = abs(pos[u][0] - pos[v][0]) + abs(pos[u][1] - pos[v][1])
            if du < 650:
                continue
            short, _ = planner.shortest_route(u, v)
            loud = max(planner_edge_noise(planner, a, b) for a, b in zip(short, short[1:]))
            gain = loud - planner.bottleneck(u, v)
            best.append((gain, du, u, v))
    best.sort(reverse=True)
    chosen = []
    for _, _, u, v in best:
        if all({u, v}.isdisjoint(p) for p in chosen):
            chosen.append((u, v))
        if len(chosen) == k:
            break
    return chosen


_NOISE = {}


def planner_edge_noise(planner, a, b):
    if not _NOISE:
        for u, v, c, _ in planner.edges:
            for key in ((u, v), (v, u)):
                _NOISE[key] = min(c, _NOISE.get(key, c))
    return _NOISE[(a, b)]


def krt_path_to(krt, leaf, target):
    """Nodes from ``leaf`` up to ``target`` in the KRT."""
    up = {}
    for _, _, _, node in krt.merges:
        up[krt.left[node]] = node
        up[krt.right[node]] = node
    path = [leaf]
    while path[-1] != target:
        path.append(up[path[-1]])
    return path


def krt_lca(krt, a, b):
    up = {}
    for _, _, _, node in krt.merges:
        up[krt.left[node]] = node
        up[krt.right[node]] = node
    seen = {a}
    while a in up:
        a = up[a]
        seen.add(a)
    while b not in seen:
        b = up[b]
    return b


def build(out_gif, out_png=None, fps=12):
    n, pos, edges = make_city()
    noise_edges = [(u, v, c) for u, v, c, _ in edges]
    trace = list(kruskal_trace(n, noise_edges))
    krt = KRT(n, noise_edges)
    planner = RoutePlanner(n, edges)
    comps = replay_components(n, trace)
    kx, ky = krt_layout(krt)
    queries = pick_queries(n, planner, pos)

    # frame plan
    frames = [("intro", 0)] * 8
    frames += [("kruskal", s) for s in range(len(trace))]
    frames += [("kruskal", len(trace) - 1)] * 14
    QLEN = 46
    for qi in range(len(queries)):
        frames += [("query", (qi, f)) for f in range(QLEN)]
    frames += [("query", (len(queries) - 1, QLEN - 1))] * 10

    fig = plt.figure(figsize=(13.2, 5.8), dpi=80)
    ax_city = fig.add_axes([0.01, 0.1, 0.47, 0.77])
    ax_krt = fig.add_axes([0.545, 0.1, 0.44, 0.76])
    cax = fig.add_axes([0.09, 0.045, 0.31, 0.022])
    sm = plt.cm.ScalarMappable(cmap=CMAP, norm=plt.Normalize(NMIN, NMAX))
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.set_label("street noise (dB)", fontsize=10.5)
    cb.ax.tick_params(labelsize=9)
    title = fig.text(0.5, 0.955, "", ha="center", va="center", fontsize=15, weight="bold")
    subtitle = fig.text(0.5, 0.905, "", ha="center", va="center", fontsize=11.5, color="#333")

    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    xlim = (min(xs) - 60, max(xs) + 60)
    ylim = (min(ys) - 60, max(ys) + 60)
    merges_by_step = {}
    k = 0
    for s, (_, _, _, ok) in enumerate(trace):
        if ok:
            merges_by_step[s] = krt.merges[k][3]
            k += 1

    def seg(u, v):
        return [pos[u], pos[v]]

    def draw_city_base(alpha=0.35, width=1.2, coloured=False):
        segs = [seg(u, v) for u, v, _, _ in edges]
        cols = [noise_color(c) if coloured else "#bbbbbb" for _, _, c, _ in edges]
        ax_city.add_collection(LineCollection(segs, colors=cols, linewidths=width, alpha=alpha, zorder=1))

    def draw_nodes(colours=None, size=26):
        for x in range(1, n + 1):
            col = colours[x] if colours else None
            ax_city.scatter(*pos[x], s=size, zorder=4,
                            c="white" if col is None else col,
                            edgecolors="#777" if col is None else "white", linewidths=0.8)

    def draw_krt(nodes, highlight=(), lca=None, threshold=None):
        ax_krt.set_xlim(-1.5, n + 0.5)
        ax_krt.set_ylim(LEAF_Y - 3, NMAX + 2)
        ax_krt.set_ylabel("noise level (dB)", fontsize=11)
        ax_krt.set_xticks([])
        for side in ("top", "right", "bottom"):
            ax_krt.spines[side].set_visible(False)
        ax_krt.scatter(range(n), [LEAF_Y] * n, s=7, c="#999", zorder=2)
        hl = set(highlight)
        for node in nodes:
            col = noise_color(krt.value[node])
            for child in (krt.left[node], krt.right[node]):
                on_path = node in hl and child in hl
                ax_krt.add_collection(LineCollection(
                    elbow(kx[child], ky[child], kx[node], ky[node]),
                    colors=QUIET_BLUE if on_path else col,
                    linewidths=3.2 if on_path else 1.4, zorder=3 if on_path else 2,
                    alpha=1 if (on_path or not hl) else 0.45))
            ax_krt.scatter(kx[node], ky[node], s=14, c=[col], zorder=3)
        if threshold is not None:
            ax_krt.axhline(threshold, color="#222", lw=1, ls="--", zorder=1)
            ax_krt.text(n + 0.3, threshold + 0.6, f"t = {threshold} dB", ha="right",
                        va="bottom", fontsize=10.5, color="#222")
        if lca is not None:
            ax_krt.scatter(kx[lca], ky[lca], s=260, facecolors="none", edgecolors=QUIET_BLUE,
                           linewidths=2.5, zorder=5)
            ax_krt.annotate(f"LCA: {krt.value[lca]} dB", (kx[lca], ky[lca]),
                            xytext=(14, 10), textcoords="offset points", fontsize=12,
                            color=QUIET_BLUE, weight="bold")

    def frame(i):
        ax_city.clear()
        ax_krt.clear()
        ax_city.set_xlim(*xlim)
        ax_city.set_ylim(*ylim)
        ax_city.set_aspect("equal")
        ax_city.axis("off")
        kind, data = frames[i]

        if kind == "intro":
            title.set_text("Quietest routes through a noisy city")
            subtitle.set_text("Street colour = noise level. Goal: the route whose loudest street is as quiet as possible.")
            draw_city_base(alpha=1, width=2.4, coloured=True)
            draw_nodes()
            draw_krt([])
            return

        if kind == "kruskal":
            s = data
            u, v, c, ok = trace[s]
            title.set_text("Kruskal adds streets from the quietest to the loudest")
            subtitle.set_text("Each merge of two neighbourhoods becomes a node of the reconstruction tree, at the height of the street's noise")
            draw_city_base()
            acc = [(a, b, cc) for a, b, cc, o in trace[:s + 1] if o]
            ax_city.add_collection(LineCollection([seg(a, b) for a, b, _ in acc],
                                                  colors=[noise_color(cc) for *_, cc in acc],
                                                  linewidths=3.2, zorder=2))
            if ok:
                ax_city.plot(*zip(*seg(u, v)), color="black", lw=6.5, zorder=1.5, solid_capstyle="round")
            else:
                ax_city.plot(*zip(*seg(u, v)), color="#d62828", lw=2.4, ls=(0, (2, 2)), zorder=3)
                mx, my = (pos[u][0] + pos[v][0]) / 2, (pos[u][1] + pos[v][1]) / 2
                ax_city.text(mx, my + 22, "cycle: skip", color="#d62828", fontsize=11,
                             ha="center", weight="bold", zorder=6)
            draw_nodes(comps[s])
            created = [merges_by_step[t] for t in range(s + 1) if t in merges_by_step]
            draw_krt(created, threshold=c)
            return

        qi, f = data
        a, b = queries[qi]
        short, short_len = planner.shortest_route(a, b)
        quiet, quiet_len = planner.quiet_short_route(a, b)
        best = planner.bottleneck(a, b)
        short_worst = max(planner_edge_noise(planner, x, y) for x, y in zip(short, short[1:]))
        title.set_text(f"Query {qi + 1}: from A to B")
        draw_city_base(alpha=0.8, width=2.2, coloured=True)

        def partial(path, frac):
            k = max(1, int(round(frac * (len(path) - 1))))
            return path[:k + 1]

        f_short = min(1, max(0, (f - 4) / 10))
        f_quiet = min(1, max(0, (f - 18) / 10))
        if f_short > 0:
            p = partial(short, f_short)
            ax_city.plot([pos[x][0] for x in p], [pos[x][1] for x in p], color=SHORT_GRAY,
                         lw=4, ls=(0, (3, 1.5)), zorder=5, solid_capstyle="round")
        if f_quiet > 0:
            p = partial(quiet, f_quiet)
            ax_city.plot([pos[x][0] for x in p], [pos[x][1] for x in p], color=QUIET_BLUE,
                         lw=5, zorder=6, solid_capstyle="round")
        lines = []
        if f >= 14:
            lines.append(f"shortest route: {short_len / 1000:.2f} km, loudest street {short_worst} dB")
        if f >= 28:
            lines.append(f"quietest route: {quiet_len / 1000:.2f} km, loudest street {best} dB")
        subtitle.set_text("   |   ".join(lines) if lines else "Shortest route first, then the quietest one")
        if f >= 30:
            for x, y in zip(quiet, quiet[1:]):
                if planner_edge_noise(planner, x, y) == best:
                    pulse = 7 + 5 * abs(((f - 30) % 8) - 4) / 4
                    ax_city.plot(*zip(*seg(x, y)), color="#111", lw=pulse + 4, zorder=5.5,
                                 solid_capstyle="round", alpha=0.35)
                    break
        draw_nodes(size=16)
        for label, x in (("A", a), ("B", b)):
            ax_city.scatter(*pos[x], s=330, c=QUIET_BLUE if f >= 18 else SHORT_GRAY,
                            zorder=8, edgecolors="white", linewidths=2)
            ax_city.text(*pos[x], label, color="white", ha="center", va="center",
                         fontsize=12, weight="bold", zorder=9)
        lca = krt_lca(krt, a, b)
        if f >= 30:
            hl = krt_path_to(krt, a, lca) + krt_path_to(krt, b, lca)
            draw_krt([m[3] for m in krt.merges], highlight=hl, lca=lca)
            for label, x in (("A", a), ("B", b)):
                ax_krt.text(kx[x], LEAF_Y - 2.2, label, ha="center", va="top", fontsize=12,
                            color=QUIET_BLUE, weight="bold")
        else:
            draw_krt([m[3] for m in krt.merges])

    anim = FuncAnimation(fig, frame, frames=len(frames), interval=1000 / fps)
    out_gif.parent.mkdir(exist_ok=True)
    anim.save(out_gif, writer=PillowWriter(fps=fps))
    if out_png is not None:
        frame(len(frames) - 1)
        fig.savefig(out_png, dpi=110)
    plt.close(fig)
    return len(frames)


if __name__ == "__main__":
    count = build(ROOT / "figures" / "kruskal_krt.gif", ROOT / "figures" / "city_routes.png")
    print(f"wrote figures/kruskal_krt.gif ({count} frames)")
