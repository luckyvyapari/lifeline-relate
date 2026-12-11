"""Self-contained HTML map (canvas, no tiles, works offline)."""
import json
from . import osm, scenario, plan, evaluate

HTML = open(__file__.replace("viz.py", "map_template.html")).read()


def build(store_path="stores/demo.rl", out="docs/map.html", data="data"):
    from . import store
    db = store.open_db(store_path, read_only=True)
    j, e, pl, rv = evaluate.load_inputs(data)
    truth = scenario.flooded_edges(e, rv)
    g = plan.load(db)
    status = {i: s["status"] for i, s in g["segs"].items()}
    any_closed = {r["id"] for r in db.execute(
        "MATCH (rep:Report {closed: true})-[:ABOUT]->(s:Segment) RETURN DISTINCT s.id AS id")}
    views = {
        "truth": truth, "static": set(), "trust": any_closed,
        "lifeline": {i for i, s in status.items() if s == "closed"},
    }
    rumor = {i for i, s in status.items() if s == "rumor"}
    segs = []
    for x in e:
        a, b = j[x["a"]], j[x["b"]]
        segs.append([round(a[0], 4), round(a[1], 4), round(b[0], 4), round(b[1], 4),
                     {"trunk": 3, "primary": 3, "secondary": 2, "tertiary": 2}.get(x["cls"], 1) + (4 if x["bridge"] else 0)])
    res = {}
    for name, blocked in views.items():
        acc = plan.village_access(g, blocked)
        res[name] = {v: (None if a is None else round(a["secs"] / 60, 1)) for v, a in acc.items()}
    ref = res["truth"]
    data_js = {
        "segs": segs,
        "flags": {n: sorted(s) for n, s in views.items()},
        "rumor": sorted(rumor),
        "villages": [{"n": v["name"], "la": float(r["la"]), "lo": float(r["lo"])} for v, r in
                     zip(pl["villages"], [{"la": v["lat"], "lo": v["lon"]} for v in pl["villages"]])],
        "hospitals": [{"n": h["name"], "la": h["lat"], "lo": h["lon"]} for h in pl["hospitals"]],
        "access": res,
    }
    db.close()
    open(out, "w").write(HTML.replace("/*DATA*/null", json.dumps(data_js, separators=(",", ":"))))
    return out
