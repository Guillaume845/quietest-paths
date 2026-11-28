"""A small imaginary city used by the animations.

Intersections sit on a jittered grid. Most streets are calm or moderately
noisy, but one avenue and one boulevard cross the town and are loud, so the
quietest route between two points on opposite sides has to choose where to
cross them. Noise is in dB (integers), lengths in metres.
"""

import math
import random

W, H = 11, 7          # intersections per row / column
SPACING = 110.0       # metres between neighbouring intersections


def make_city(seed=4):
    rng = random.Random(seed)
    idx = lambda x, y: 1 + x + W * y
    pos = {}
    for y in range(H):
        for x in range(W):
            pos[idx(x, y)] = (x * SPACING + rng.uniform(-28, 28), y * SPACING + rng.uniform(-28, 28))

    avenue_row, boulevard_col = 3, 6

    def noise(kind):
        if kind == "loud":
            return rng.randint(72, 84)
        if kind == "medium":
            return rng.randint(55, 68)
        return rng.randint(38, 56)

    candidates = []
    for y in range(H):
        for x in range(W):
            if x + 1 < W:
                kind = "loud" if y == avenue_row else rng.choice(["calm", "calm", "medium"])
                candidates.append((idx(x, y), idx(x + 1, y), kind))
            if y + 1 < H:
                kind = "loud" if x == boulevard_col else rng.choice(["calm", "calm", "medium"])
                candidates.append((idx(x, y), idx(x, y + 1), kind))
    for _ in range(9):  # a few diagonal shortcuts
        x, y = rng.randrange(W - 1), rng.randrange(H - 1)
        candidates.append((idx(x, y), idx(x + 1, y + 1), rng.choice(["calm", "medium"])))

    # Drop some ordinary streets (never the avenue or the boulevard) while
    # keeping the city connected.
    rng.shuffle(candidates)
    n = W * H
    edges = []
    removable = []
    for u, v, kind in candidates:
        (edges if kind == "loud" else removable).append((u, v, kind))
    keep = list(removable)
    for e in removable:
        if rng.random() < 0.16:
            trial = [k for k in keep if k is not e]
            if _connected(n, edges + trial):
                keep = trial
    edges += keep

    out = []
    for u, v, kind in edges:
        (x1, y1), (x2, y2) = pos[u], pos[v]
        out.append((u, v, noise(kind), round(math.hypot(x2 - x1, y2 - y1), 1)))
    return n, pos, out


def _connected(n, edges):
    adj = [[] for _ in range(n + 1)]
    for u, v, *_ in edges:
        adj[u].append(v)
        adj[v].append(u)
    seen = {1}
    stack = [1]
    while stack:
        for y in adj[stack.pop()]:
            if y not in seen:
                seen.add(y)
                stack.append(y)
    return len(seen) == n
