"""Turn raw OpenStreetMap JSON (Overpass) into a contracted junction graph."""
import json
from collections import Counter
from .geo import hav, Grid

SPEED_KMH = {"trunk": 55, "primary": 50, "secondary": 40, "tertiary": 35,
             "unclassified": 25, "residential": 20}


def load_roads(path):
    ways = json.load(open(path))["elements"]
    use = Counter()
    for w in ways:
        for n in w["nodes"]:
            use[n] += 1
    coords, edges = {}, []
    for w in ways:
        nodes, geom, tags = w["nodes"], w["geometry"], w.get("tags", {})
        for n, g in zip(nodes, geom):
            coords[n] = (g["lat"], g["lon"])
        is_br = tags.get("bridge") not in (None, "no")
        cls = tags.get("highway", "residential")
        cut = [0] + [i for i in range(1, len(nodes) - 1) if use[nodes[i]] > 1] + [len(nodes) - 1]
        for a, b in zip(cut, cut[1:]):
            if a == b:
                continue
            seg = list(range(a, b + 1))
            length = sum(hav(geom[i]["lat"], geom[i]["lon"], geom[i + 1]["lat"], geom[i + 1]["lon"])
                         for i in seg[:-1])
            mid = geom[seg[len(seg) // 2]]
            edges.append({
                "a": nodes[a], "b": nodes[b], "way": w["id"], "cls": cls,
                "name": tags.get("name") or tags.get("name:en") or tags.get("ref") or "",
                "bridge": is_br, "len": round(length, 1),
                "lat": mid["lat"], "lon": mid["lon"],
                "pts": [(round(geom[i]["lat"], 5), round(geom[i]["lon"], 5)) for i in seg],
                "secs": length / (SPEED_KMH.get(cls, 20) / 3.6),
            })
    # largest connected component only (drop isolated fragments at bbox edge)
    adj = {}
    for i, e in enumerate(edges):
        adj.setdefault(e["a"], []).append(e["b"])
        adj.setdefault(e["b"], []).append(e["a"])
    seen, best = set(), set()
    for s in adj:
        if s in seen:
            continue
        comp, st = set(), [s]
        while st:
            x = st.pop()
            if x in comp:
                continue
            comp.add(x)
            st.extend(adj[x])
        seen |= comp
        if len(comp) > len(best):
            best = comp
    edges = [e for e in edges if e["a"] in best and e["b"] in best]
    juncs = {n: coords[n] for e in edges for n in (e["a"], e["b"])}
    for i, e in enumerate(edges):
        e["id"] = i
    return juncs, edges


def load_places(path):
    out = {"villages": [], "hospitals": []}
    for el in json.load(open(path))["elements"]:
        t = el.get("tags", {})
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if lat is None:
            continue
        if t.get("place") and t.get("name"):
            out["villages"].append({"name": t["name"], "lat": lat, "lon": lon, "kind": t["place"]})
        elif t.get("amenity") == "hospital":
            out["hospitals"].append({"name": t.get("name") or t.get("name:en") or "Hospital (unnamed)",
                                     "lat": lat, "lon": lon})
    # de-duplicate by name+rounded position
    def dedup(xs):
        seen, res = set(), []
        for x in xs:
            k = (x["name"], round(x["lat"], 3), round(x["lon"], 3))
            if k not in seen:
                seen.add(k)
                res.append(x)
        return res
    out["villages"] = dedup(out["villages"])
    out["hospitals"] = dedup(out["hospitals"])
    return out


def load_rivers(path):
    pts = []
    for w in json.load(open(path))["elements"]:
        t = w.get("tags", {})
        if t.get("waterway") == "river":
            g = w["geometry"]
            for a, b in zip(g, g[1:]):
                d = hav(a["lat"], a["lon"], b["lat"], b["lon"])
                n = max(1, int(d // 40))
                for k in range(n + 1):
                    f = k / n
                    pts.append((a["lat"] + (b["lat"] - a["lat"]) * f, a["lon"] + (b["lon"] - a["lon"]) * f))
    return pts


def snap(items, juncs):
    g = Grid(0.01)
    for jid, (la, lo) in juncs.items():
        g.add(jid, la, lo)
    for it in items:
        r = g.nearest(it["lat"], it["lon"], 4000)
        it["junction"] = r[0] if r else None
        it["snap_m"] = round(r[1], 1) if r else None
    return [i for i in items if i["junction"] is not None]
