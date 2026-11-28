"""Road noise from the official strategic noise map of Paris.

The map is the 2022 strategic noise map of the road network of Paris (type A,
Lden indicator), produced by Bruitparif and published by the DRIEAT
Ile-de-France on data.gouv.fr under the Licence Ouverte 2.0. It is a modelled
map (computed from traffic, as required by the European directive
2002/49/EC), not a set of microphone readings. It is made of polygons, each
one labelled with a 5 dB class of Lden: 55-60, 60-65, 65-70, 70-75 and 75 or
more. Places outside every polygon are below 55 dB.

The polygons of the study area are downloaded once from the public WFS
service into ``data/paris/noise_map/`` (not committed).

A street segment gets the class of its loudest point: points are sampled
every 5 m along the straight segment between its two ends, leaving out the
first and last 5 m, so that a quiet street is not counted as loud just
because it ends on a boulevard (crossing the boulevard is a separate
segment). Very short segments use their midpoint.
"""

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "paris" / "noise_map"
WFS = ("https://ogc.geo-ide.developpement-durable.gouv.fr/wxs?map=/opt/data/stack/mapfiles/1.4/"
       "org_3954051/fr-120066022-orphan-63989501-bf01-4322-b948-5cd1b8b03e05.internet.map")
LAYER = "ms:N_BRUIT_ZBR_INFRA_R_A_LD_S_075"   # road network, type A, Lden
BBOX = (48.832, 2.312, 48.864, 2.372)          # lat/lon box around the 5th and 6th
PAGE = 2000
BELOW = 50          # value used for "below 55 dB"
STEP_M = 5.0
SOURCE = ("Strategic noise map of Paris, road traffic, Lden, 2022 (Bruitparif, "
          "published by DRIEAT Ile-de-France, Licence Ouverte 2.0)")


def label(c):
    """Human readable class for a noise value of this module."""
    if c < 55:
        return "below 55 dB"
    if c >= 75:
        return "75 dB or more"
    return f"{c}-{c + 5} dB"


def download():
    """Fetch the polygons of the study area, one GML file per page."""
    import urllib.request

    CACHE.mkdir(parents=True, exist_ok=True)
    files, start = [], 0
    while True:
        path = CACHE / f"page_{start // PAGE:02d}.gml"
        if not path.exists():
            url = (f"{WFS}&SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES={LAYER}"
                   f"&BBOX={BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]},urn:ogc:def:crs:EPSG::4326"
                   f"&COUNT={PAGE}&STARTINDEX={start}")
            with urllib.request.urlopen(url, timeout=300) as r:
                path.write_bytes(r.read())
        text = path.read_text(encoding="utf-8", errors="replace")
        files.append(path)
        if 'numberReturned="0"' in text or text.count("<ms:legende>") < PAGE:
            break
        start += PAGE
    return files


def load_zones():
    """Return a list of (shapely polygon in lon/lat, lower bound of the class)."""
    import geopandas as gpd
    import pandas as pd

    frames = []
    for path in download():
        if "<ms:legende>" not in path.read_text(encoding="utf-8", errors="replace"):
            continue
        frames.append(gpd.read_file(path))
    zones = pd.concat(frames, ignore_index=True)
    if zones.crs is not None and zones.crs.to_epsg() != 4326:
        zones = zones.to_crs(4326)
    out = []
    for geom, value in zip(zones.geometry, zones["legende"]):
        if geom is None or geom.is_empty:
            continue
        # some GML readers return (lat, lon); the area is around (48.85, 2.34)
        if geom.bounds[0] > 40:
            from shapely.ops import transform
            geom = transform(lambda x, y, z=None: (y, x), geom)
        out.append((geom, int(value)))
    return out


def edge_noise(coords, segments):
    """segments: list of (u, v). Returns the noise class of each segment."""
    from shapely import STRtree, points

    zones = load_zones()
    tree = STRtree([g for g, _ in zones])
    values = [c for _, c in zones]
    kx, ky = 111_320 * math.cos(math.radians(48.85)), 110_540

    owner, xs, ys = [], [], []
    for i, (u, v) in enumerate(segments):
        (x1, y1), (x2, y2) = coords[u], coords[v]
        length = math.hypot((x2 - x1) * kx, (y2 - y1) * ky)
        if length <= 2 * STEP_M:
            ts = [0.5]
        else:
            k = int((length - 2 * STEP_M) // STEP_M)
            ts = [(STEP_M + j * STEP_M) / length for j in range(k + 1)]
        for t in ts:
            owner.append(i)
            xs.append(x1 + t * (x2 - x1))
            ys.append(y1 + t * (y2 - y1))

    noise = [BELOW] * len(segments)
    pts, zone = tree.query(points(xs, ys), predicate="within")
    for p, z in zip(pts, zone):
        i = owner[p]
        if values[z] > noise[i]:
            noise[i] = values[z]
    return noise
