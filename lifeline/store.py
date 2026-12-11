"""Lifeline graph schema + loader on Relate (single .rl file)."""
import relate

SCHEMA = [
    "CREATE INDEX junction_id IF NOT EXISTS FOR (j:Junction) ON (j.id)",
    "CREATE INDEX seg_id IF NOT EXISTS FOR (s:Segment) ON (s.id)",
    "CREATE INDEX village_name IF NOT EXISTS FOR (v:Village) ON (v.name)",
    "CREATE INDEX source_id IF NOT EXISTS FOR (s:Source) ON (s.id)",
]
SPATIAL = [
    "CREATE POINT INDEX seg_loc IF NOT EXISTS FOR (s:Segment) ON s.loc",
    "CREATE POINT INDEX village_loc IF NOT EXISTS FOR (v:Village) ON v.loc",
    "CREATE POINT INDEX hosp_loc IF NOT EXISTS FOR (h:Hospital) ON h.loc",
    "CREATE FULLTEXT INDEX report_text IF NOT EXISTS FOR (r:Report) ON EACH [r.text]",
]
PT = "point({latitude: r.lat, longitude: r.lon})"


def batches(xs, n=2000):
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def open_db(path, wait=15.0, read_only=False):
    """Open a store; Relate allows ONE writer per file, so wait briefly if another process is closing it."""
    import time
    end = time.time() + wait
    while True:
        try:
            return relate.connect(path, read_only=True) if read_only else relate.connect(path)
        except relate.exceptions.OperationalError as e:
            if "locked" not in str(e) or time.time() > end:
                raise
            time.sleep(0.3)


def build(db, juncs, edges, places, sources):
    for q in SCHEMA:
        db.execute(q)
    for b in batches([{"id": k, "lat": v[0], "lon": v[1]} for k, v in juncs.items()]):
        db.execute(f"UNWIND $rows AS r CREATE (:Junction {{id: r.id, loc: {PT}}})", {"rows": b})
    for b in batches([{"id": e["id"], "a": e["a"], "b": e["b"], "cls": e["cls"], "name": e["name"],
                       "bridge": e["bridge"], "len": e["len"], "secs": round(e["secs"], 1),
                       "lat": e["lat"], "lon": e["lon"], "way": e["way"]} for e in edges]):
        db.execute(
            "UNWIND $rows AS r "
            "MATCH (a:Junction {id: r.a}), (b:Junction {id: r.b}) "
            f"CREATE (s:Segment {{id: r.id, cls: r.cls, name: r.name, bridge: r.bridge, len_m: r.len, "
            f"secs: r.secs, way: r.way, status: 'open', loc: {PT}}}) "
            "CREATE (s)-[:FROM]->(a), (s)-[:TO]->(b)", {"rows": b})
    db.execute("UNWIND $rows AS r CREATE (:Village {name: r.name, kind: r.kind, loc: " + PT + ", junction: r.junction})",
               {"rows": places["villages"]})
    db.execute("UNWIND $rows AS r CREATE (:Hospital {name: r.name, loc: " + PT + ", junction: r.junction})",
               {"rows": places["hospitals"]})
    db.execute("MATCH (v:Village) MATCH (j:Junction {id: v.junction}) CREATE (v)-[:AT]->(j)")
    db.execute("MATCH (h:Hospital) MATCH (j:Junction {id: h.junction}) CREATE (h)-[:AT]->(j)")
    db.execute("UNWIND $rows AS s CREATE (:Source {id: s.id, kind: s.kind, weight: s.weight, grp: s.grp})",
               {"rows": [{"id": a, "kind": b, "weight": c, "grp": d} for a, b, c, d in sources]})
    for q in SPATIAL:
        db.execute(q)
