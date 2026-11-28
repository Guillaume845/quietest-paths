"""Second animation: why Tarjan with union by rank gives wrong answers.

Left: the spanning tree, explored by the DFS (white = not seen yet, yellow =
on the DFS stack, grey = finished). Right: the same vertices, but the arrows
are the pointers of the disjoint-set forest, labelled with the noise stored
on them. With union by rank some arrows point *down* the tree: a parent gets
hung under one of its children, and the stored maxima then describe the path
to the wrong vertex.

The tree is the smallest-looking one found by a seeded search where the
answer is wrong for a query whose endpoints sit in different branches.
Events come from ``answer_tarjan_rank_buggy(trace=...)``, i.e. the real code.

    python simulation/make_tarjan_bug.py      # writes figures/tarjan_bug.gif and .png
"""

import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import FancyArrowPatch

from quietest_paths import answer_oracle, answer_tarjan_rank_buggy
from quietest_paths.mst import root_tree

ROOT = Path(__file__).resolve().parents[1]
YELLOW, GREY, RED, GREEN, BLUE = "#f4c430", "#9a9a9a", "#d62828", "#2a9d58", "#1f5fbf"


def find_example(seed=11, n=7):
    rng = random.Random(seed)
    for _ in range(20000):
        parents = [rng.randint(1, i - 1) for i in range(2, n + 1)]
        noise = rng.sample(range(10, 100, 10), n - 1)
        edges = [(p, i, c) for i, p, c in zip(range(2, n + 1), parents, noise)]
        par, _, depth, _ = root_tree(n, edges)
        for u in range(2, n + 1):
            for v in range(u + 1, n + 1):
                if depth[u] < 2 or depth[v] < 1:
                    continue
                got = answer_tarjan_rank_buggy(n, edges, [(u, v)], tree_edges=edges)[0]
                want = answer_oracle(n, edges, [(u, v)])[0]
                a, b = u, v  # LCA must differ from both endpoints
                while depth[a] > depth[b]:
                    a = par[a]
                while depth[b] > depth[a]:
                    b = par[b]
                while a != b:
                    a, b = par[a], par[b]
                if got != want and a not in (u, v) and want - got >= 30:
                    return n, edges, (u, v)
    raise RuntimeError("no example found")


def layout(n, edges):
    par, _, depth, order = root_tree(n, edges)
    children = {x: [] for x in range(1, n + 1)}
    for x in order[1:]:
        children[par[x]].append(x)
    xs, counter = {}, [0]

    def place(x):
        if not children[x]:
            xs[x] = counter[0]
            counter[0] += 1
            return
        for c in children[x]:
            place(c)
        xs[x] = sum(xs[c] for c in children[x]) / len(children[x])

    place(1)
    return {x: (xs[x], -depth[x]) for x in range(1, n + 1)}, par


def build(out_gif, fps=2):
    n, edges, bad_query = find_example()
    pos, tree_par = layout(n, edges)
    noise_of = {}
    for u, v, c in edges:
        noise_of[(u, v)] = noise_of[(v, u)] = c

    # a second query that the rank version gets right, for contrast
    queries = [bad_query]
    for u in range(2, n + 1):
        for v in range(u + 1, n + 1):
            if (u, v) != bad_query and answer_tarjan_rank_buggy(n, edges, [(u, v)], tree_edges=edges) == \
                    answer_oracle(n, edges, [(u, v)]) and tree_par[u] != v and tree_par[v] != u:
                queries.append((u, v))
                break
        if len(queries) == 2:
            break
    truth = answer_oracle(n, edges, queries)

    events = []
    answer_tarjan_rank_buggy(n, edges, queries, tree_edges=edges,
                             trace=lambda e, s: events.append((e, s)))

    frames = []
    for e, s in events:
        hold = 5 if e[0] == "query" else (2 if e[0] == "union" else 1)
        frames += [(e, s)] * hold
    frames = [(None, events[0][1])] * 3 + frames + [frames[-1]] * 4

    fig, (ax_t, ax_d) = plt.subplots(1, 2, figsize=(11.5, 5.6), dpi=80)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.8, bottom=0.17, wspace=0.08)
    title = fig.text(0.5, 0.95, "Tarjan's offline LCA with union by rank: the bug", ha="center",
                     fontsize=15, weight="bold")
    qtext = "Queries: " + ",  ".join(f"({u}, {v})" for u, v in queries)
    fig.text(0.5, 0.895, qtext, ha="center", fontsize=11.5, color="#333")
    caption = fig.text(0.5, 0.06, "", ha="center", fontsize=12.5)

    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]

    def frame(i):
        event, st = frames[i]
        for ax in (ax_t, ax_d):
            ax.clear()
            ax.set_xlim(min(xs) - 0.8, max(xs) + 0.8)
            ax.set_ylim(min(ys) - 0.6, max(ys) + 0.5)
            ax.axis("off")
        ax_t.set_title("spanning tree, explored by the DFS", fontsize=12)
        ax_d.set_title("disjoint-set forest (arrows) with stored max noise", fontsize=12)
        ax_d.text(0.5, 1.0, "blue: points to a tree ancestor     red: points somewhere else",
                  transform=ax_d.transAxes, ha="center", va="top", fontsize=10, color="#555")

        for x in range(2, n + 1):
            p = tree_par[x]
            (x1, y1), (x2, y2) = pos[x], pos[p]
            ax_t.plot([x1, x2], [y1, y2], color="#555", lw=2, zorder=1)
            ax_t.text((x1 + x2) / 2 + 0.08, (y1 + y2) / 2, f"{noise_of[(x, p)]}", fontsize=11,
                      color="#333", ha="left", va="center")
            ax_d.plot([x1, x2], [y1, y2], color="#e3e3e3", lw=2, zorder=0)

        on_stack = set(st["stack"])
        for x in range(1, n + 1):
            col = GREY if st["visited"][x] else (YELLOW if x in on_stack else "white")
            for ax in (ax_t, ax_d):
                ax.scatter(*pos[x], s=620, c=col, edgecolors="#333", linewidths=1.5, zorder=3)
                ax.text(*pos[x], str(x), ha="center", va="center", fontsize=13, weight="bold", zorder=4)

        parent, mx = st["parent"], st["max_noise"]
        for x in range(1, n + 1):
            p = parent[x]
            if p == x:
                continue
            a = tree_par[x]  # is p a tree ancestor of x?
            while a != -1 and a != p:
                a = tree_par[a]
            col = BLUE if a == p else RED
            arr = FancyArrowPatch(pos[x], pos[p], arrowstyle="-|>", mutation_scale=18, lw=2.2,
                                  color=col, shrinkA=15, shrinkB=15, zorder=2,
                                  connectionstyle="arc3,rad=0.25")
            ax_d.add_patch(arr)
            mxp = ((pos[x][0] + pos[p][0]) / 2 + 0.18, (pos[x][1] + pos[p][1]) / 2 + 0.12)
            ax_d.text(*mxp, str(mx[x]), color=col, fontsize=11, weight="bold", zorder=5)

        caption.set_color("#222")
        if event is None:
            caption.set_text("Answer = loudest edge between the two vertices of a query (noise on the tree edges)")
        elif event[0] == "enter":
            caption.set_text(f"DFS enters vertex {event[1]}")
        elif event[0] == "finish":
            caption.set_text(f"vertex {event[1]} is finished (its whole subtree has been explored)")
        elif event[0] == "union":
            _, c, p, r = event
            if r == p:
                msg = f"union({c}, {p}): the set of {c} now hangs under its tree parent {p}, as Tarjan intends"
            else:
                msg = f"union({c}, {p}): by rank, the merged set is rooted at {r}, not at the tree parent {p}"
            caption.set_text(msg)
        else:
            _, u, v, lca, got = event
            k = queries.index((min(u, v), max(u, v)))
            ok = got == truth[k]
            caption.set_text(f"query ({u}, {v}): LCA = {lca} (correct).  Max computed = {got},  true answer = {truth[k]}"
                             + ("" if ok else "   WRONG"))
            caption.set_color(GREEN if ok else RED)

    anim = FuncAnimation(fig, frame, frames=len(frames))
    out_gif.parent.mkdir(exist_ok=True)
    anim.save(out_gif, writer=PillowWriter(fps=fps))
    # a still of the first wrong answer, for the README and the report
    k = next(i for i, (e, _) in enumerate(frames) if e and e[0] == "query")
    frame(k)
    fig.savefig(out_gif.with_suffix(".png"), dpi=110)
    plt.close(fig)
    return n, edges, queries


if __name__ == "__main__":
    n, edges, queries = build(ROOT / "figures" / "tarjan_bug.gif")
    print(f"wrote figures/tarjan_bug.gif, tree {edges}, queries {queries}")
