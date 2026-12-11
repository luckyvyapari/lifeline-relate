"""Intake agent: free-text field report -> PROPOSED graph facts, committed in a Relate transaction.

Rule-based by default (no API key, deterministic). Any LLM agent can replace
`parse()` and call `propose()` through Relate's MCP `write_cypher` tool.
"""
import re

PAT = re.compile(r"^(?P<what>.+?) near (?P<where>.+?) (?P<verb>is .+?|water .+?)(?: \U0001F4CD(?P<lat>-?[0-9.]+),(?P<lon>-?[0-9.]+))?$")
CLOSED = re.compile(r"under water|closed|cut off", re.I)


def parse(text):
    m = PAT.match(text.strip())
    if not m:
        return None
    pin = (float(m["lat"]), float(m["lon"])) if m["lat"] else None
    return {"what": m["what"], "where": m["where"], "closed": bool(CLOSED.search(m["verb"])), "pin": pin}


def candidates(db, village, radius=3500):
    return list(db.execute(
        "MATCH (v:Village {name: $v}) "
        "MATCH (s:Segment) WITH v, s, point.distance(s.loc, v.loc) AS d WHERE d < $r "
        "RETURN s.id AS id, s.name AS name, s.cls AS cls, s.bridge AS bridge, d ORDER BY d LIMIT 400",
        {"v": village, "r": radius}))


def by_pin(db, parsed, radius=120):
    la, lo = parsed["pin"]
    what = parsed["what"].lower()
    rows = list(db.execute(
        "MATCH (s:Segment) WITH s, point.distance(s.loc, point({latitude: $la, longitude: $lo})) AS d "
        "WHERE d < $r RETURN s.id AS id, s.name AS name, s.cls AS cls, s.bridge AS bridge, d ORDER BY d LIMIT 30",
        {"la": la, "lo": lo, "r": radius}))
    if what == "bridge":
        rows = [r for r in rows if r["bridge"]]
    else:
        rows = [r for r in rows if r["name"].lower() == what or (not r["name"] and what.startswith(r["cls"]))]
    return {"seg": rows[0]["id"], "conf": 0.95} if rows else None


def resolve(db, parsed, cache):
    if parsed.get("pin"):
        hit = by_pin(db, parsed)
        if hit:
            return hit
    v = parsed["where"]
    if v not in cache:
        cache[v] = candidates(db, v)
    what = parsed["what"].lower()
    cands = cache[v]
    if what == "bridge":
        pool = [c for c in cands if c["bridge"]]
        conf = 0.7
    else:
        pool = [c for c in cands if c["name"].lower() == what]
        conf = 0.9
        if not pool and what.endswith(" road") and what[:-5] in {c["cls"] for c in cands}:
            pool = [c for c in cands if c["cls"] == what[:-5] and not c["name"]]
            conf = 0.5
    if not pool:
        return None
    best = pool[0]
    return {"seg": best["id"], "conf": conf if len(pool) > 1 else min(1.0, conf + 0.1)}


def propose(db, reports):
    """Insert Report nodes + ABOUT claims inside ONE transaction; returns stats."""
    cache, rows, miss = {}, [], 0
    for i, r in enumerate(reports):
        p = parse(r["text"])
        hit = resolve(db, p, cache) if p else None
        if not hit:
            miss += 1
            continue
        rows.append({"rid": i, "text": r["text"], "t": r["t"], "closed": p["closed"],
                     "src": r["src"], "seg": hit["seg"], "conf": hit["conf"], "truth_seg": r.get("edge")})
    db.autocommit = False
    try:
        for i in range(0, len(rows), 500):
            db.execute(
                "UNWIND $rows AS r "
                "MATCH (s:Segment {id: r.seg}), (src:Source {id: r.src}) "
                "CREATE (rep:Report {id: r.rid, text: r.text, t: r.t, closed: r.closed}) "
                "CREATE (rep)-[:BY]->(src), (rep)-[:ABOUT {conf: r.conf}]->(s)", {"rows": rows[i:i + 500]})
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.autocommit = True
    exact = sum(1 for r in rows if r["truth_seg"] is not None and r["truth_seg"] == r["seg"])
    return {"reports": len(reports), "linked": len(rows), "unlinked": miss, "linked_to_exact_segment": exact}
