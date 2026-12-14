"""World map paths without a GIS stack: decode world-atlas TopoJSON, project (Mercator), emit SVG paths."""
import json, math
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data" / "maps"


@lru_cache(None)
def countries(detail="50m"):
    t = json.loads((DATA / f"countries-{detail}.json").read_text())
    sx, sy = t["transform"]["scale"]; tx, ty = t["transform"]["translate"]
    arcs = []
    for arc in t["arcs"]:  # delta-decoded, quantized -> lon/lat
        x = y = 0; pts = []
        for dx, dy in arc:
            x += dx; y += dy; pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def ring(ids):
        out = []
        for i in ids:
            a = arcs[i] if i >= 0 else arcs[~i][::-1]
            out.extend(a if not out else a[1:])
        return out

    res = {}
    for g in t["objects"]["countries"]["geometries"]:
        polys = g["arcs"] if g["type"] == "MultiPolygon" else ([g["arcs"]] if g["type"] == "Polygon" else [])
        res[g.get("properties", {}).get("name", g.get("id"))] = [[ring(r) for r in p] for p in polys]
    return res


def merc(lon, lat):
    lat = max(-85, min(85, lat))
    return lon, math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


class Map:
    """Fit a lon/lat box into a w x h canvas (Mercator)."""
    def __init__(self, bbox, w, h, pad=0.06):
        (lo0, la0, lo1, la1) = bbox
        x0, y0 = merc(lo0, la0); x1, y1 = merc(lo1, la1)
        s = min(w * (1 - 2 * pad) / max(1e-6, x1 - x0), h * (1 - 2 * pad) / max(1e-6, y1 - y0))
        self.s, self.cx, self.cy, self.w, self.h = s, (x0 + x1) / 2, (y0 + y1) / 2, w, h

    def xy(self, lon, lat):
        x, y = merc(lon, lat)
        return self.w / 2 + (x - self.cx) * self.s, self.h / 2 - (y - self.cy) * self.s

    def path(self, polys):
        d = []
        for p in polys:
            for r in p:
                if len(r) < 3:
                    continue
                seg, prev = [], None
                for lo, la in r:  # break the ring where it jumps across the date line
                    if prev is not None and abs(lo - prev) > 180:
                        d.append("M" + "L".join(seg)); seg = []
                    x, y = self.xy(lo, la); seg.append(f"{x:.1f},{y:.1f}"); prev = lo
                d.append("M" + "L".join(seg) + "Z")
        return "".join(d)


def bbox_of(names, detail="50m", pad_deg=2.0):
    C = countries(detail)
    xs, ys = [], []
    for n in names:
        for p in C.get(n, []):
            for r in p:
                for lo, la in r:
                    xs.append(lo); ys.append(la)
    if not xs:
        return (-170, -58, 180, 80)
    return (min(xs) - pad_deg, min(ys) - pad_deg, max(xs) + pad_deg, max(ys) + pad_deg)
