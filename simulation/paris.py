"""The walking network of two Paris arrondissements, with a noise level per street.

Street geometry comes from OpenStreetMap (through osmnx) and is downloaded
once into ``data/paris/``. The noise of each street comes from the official
strategic noise map of Paris (see ``noise_map.py``).

For comparison, ``type_noise`` gives the rough estimate used before the map
was plugged in: a level guessed from the type of the street (a primary road
is loud, a path in a garden is quiet), chosen by hand.

Sidewalks and crossings mapped as separate footways are as loud as the road
they follow or cross, so they inherit the noise of the nearest road segment
(within 30 m) instead of the quiet value of a footpath.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "paris"
PLACES = ["5th Arrondissement, Paris, France", "6th Arrondissement, Paris, France"]

NOISE_BY_TYPE = {
    "motorway": 80, "trunk": 78, "primary": 74, "secondary": 70, "tertiary": 66,
    "unclassified": 60, "residential": 57, "service": 54, "living_street": 50,
    "pedestrian": 48, "footway": 45, "path": 42, "steps": 46, "track": 44,
    "cycleway": 52, "corridor": 46, "bridleway": 44,
}
DEFAULT_NOISE = 58
ROADS = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified",
         "residential", "service", "living_street"}
SNAP_METRES = 30.0


def _first(value):
    return value[0] if isinstance(value, list) else (value or "")


def type_noise(kind):
    return NOISE_BY_TYPE.get(kind, NOISE_BY_TYPE.get(kind.replace("_link", ""), DEFAULT_NOISE))


def assign_noise(coords, raw, roads):
    """raw: list of (u, v, highway, footway, length) for the walking network.
    roads: list of (lon1, lat1, lon2, lat2, highway, length) for the road
    network, which contains the big boulevards that the walking network only
    has as separate sidewalks. Returns the noise of every walking edge."""
    import math
    kx, ky = 111_320 * math.cos(math.radians(48.85)), 110_540
    cell = SNAP_METRES
    grid = {}
    segments = [(coords[u], coords[v], kind, length) for u, v, kind, _, length in raw]
    segments += [((x1, y1), (x2, y2), kind, length) for x1, y1, x2, y2, kind, length in roads]
    for (x1, y1), (x2, y2), kind, length in segments:
        base = kind.replace("_link", "")
        if base not in ROADS:
            continue
        steps = max(1, int(length // 10))
        for k in range(steps + 1):
            t = k / steps
            x, y = (x1 + t * (x2 - x1)) * kx, (y1 + t * (y2 - y1)) * ky
            grid.setdefault((int(x // cell), int(y // cell)), []).append((x, y, type_noise(kind)))
    noise = []
    for u, v, kind, footway, _ in raw:
        c = type_noise(kind)
        if kind == "footway" and footway in ("sidewalk", "crossing"):
            (x1, y1), (x2, y2) = coords[u], coords[v]
            mx, my = (x1 + x2) / 2 * kx, (y1 + y2) / 2 * ky
            gx, gy = int(mx // cell), int(my // cell)
            best, near = SNAP_METRES ** 2, None
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for x, y, road in grid.get((gx + dx, gy + dy), ()):
                        d = (x - mx) ** 2 + (y - my) ** 2
                        if d < best:
                            best, near = d, road
            c = near if near is not None else NOISE_BY_TYPE["residential"]
        noise.append(c)
    return noise


def load_paris(source="map"):
    """Return ``n, coords, edges`` with vertices 1..n, ``coords[i] = (lon, lat)``
    and edges ``(u, v, noise, length_in_metres)`` (one per pair of vertices,
    keeping the quietest street if there are several). ``source`` is "map"
    (strategic noise map) or "types" (estimate from the street types)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / "walk_graph_raw.json"
    if cached.exists():
        data = json.loads(cached.read_text())
        return _finish(data["n"], [tuple(c) if c else None for c in data["coords"]], data["raw"], data["roads"], source)

    import networkx as nx
    import osmnx as ox

    ox.settings.cache_folder = str(CACHE / "osmnx_cache")
    ox.settings.useful_tags_way = list(ox.settings.useful_tags_way) + ["footway"]
    g = ox.graph_from_place(PLACES, network_type="walk", simplify=True)
    g = g.to_undirected()
    largest = max(nx.connected_components(g), key=len)
    g = g.subgraph(largest).copy()

    ids = {node: i + 1 for i, node in enumerate(g.nodes)}
    coords = [None] + [(round(g.nodes[v]["x"], 6), round(g.nodes[v]["y"], 6)) for v in g.nodes]
    raw = []
    for a, b, data in g.edges(data=True):
        u, v = sorted((ids[a], ids[b]))
        if u != v:
            raw.append((u, v, _first(data.get("highway")), _first(data.get("footway")),
                        round(float(data["length"]), 1)))
    n = len(ids)
    drive = ox.graph_from_place(PLACES, network_type="drive", simplify=True)
    roads = []
    for a, b, data in drive.edges(data=True):
        roads.append((round(drive.nodes[a]["x"], 6), round(drive.nodes[a]["y"], 6),
                      round(drive.nodes[b]["x"], 6), round(drive.nodes[b]["y"], 6),
                      _first(data.get("highway")), round(float(data["length"]), 1)))
    cached.write_text(json.dumps({"n": n, "coords": coords, "raw": raw, "roads": roads}))
    return _finish(n, coords, raw, roads, source)


def street_noise(coords, raw, roads, source):
    if source == "map":
        from noise_map import edge_noise
        return edge_noise(coords, [(u, v) for u, v, *_ in raw])
    return assign_noise(coords, raw, roads)


def _finish(n, coords, raw, roads, source):
    best = {}
    for (u, v, _, _, length), c in zip(raw, street_noise(coords, raw, roads, source)):
        cand = (c, length)
        if (u, v) not in best or cand < best[(u, v)]:
            best[(u, v)] = cand
    edges = [(u, v, c, length) for (u, v), (c, length) in sorted(best.items())]
    return n, coords, edges


def nearest(coords, lon, lat):
    best, arg = float("inf"), None
    for i, c in enumerate(coords):
        if c is None:
            continue
        d = (c[0] - lon) ** 2 + ((c[1] - lat) * 1.5) ** 2
        if d < best:
            best, arg = d, i
    return arg


if __name__ == "__main__":
    n, coords, edges = load_paris()
    print(f"{n} intersections, {len(edges)} street segments")
