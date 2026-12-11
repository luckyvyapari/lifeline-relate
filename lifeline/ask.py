"""Answers an agent can ask. Every answer carries receipts (graph paths + reports)."""
from . import plan, belief


def cut_off(db, g=None):
    g = g or plan.load(db)
    blocked = {i for i, s in g["segs"].items() if s["status"] == "closed"}
    acc = plan.village_access(g, blocked)
    return sorted(v for v, a in acc.items() if a is None), g, blocked


def route(db, village, g=None, with_receipts=True):
    g = g or plan.load(db)
    names = [v["name"] for v in g["vill"]]
    if village not in names:
        import difflib
        return {"village": village, "error": "unknown village",
                "did_you_mean": difflib.get_close_matches(village, names, n=3, cutoff=0.5)}
    blocked = {i for i, s in g["segs"].items() if s["status"] == "closed"}
    a = plan.village_access(g, blocked).get(village)
    if a is None:
        return {"village": village, "reachable": False}
    rumours = [sid for sid in a["path"] if g["segs"][sid]["status"] == "rumor"]
    res = {"village": village, "reachable": True, "hospital": a["hospital"],
           "minutes": round(a["secs"] / 60, 1), "segments": len(a["path"]),
           "verify_first": [{"segment": s, "road": g["segs"][s]["name"] or g["segs"][s]["cls"]} for s in rumours]}
    if with_receipts and rumours:
        res["receipts"] = {s: belief.receipts(db, s) for s in rumours[:3]}
    return res


def best_repair(db, g=None, top=5):
    """Which ONE closed segment, once reopened, reconnects the most cut-off villages?"""
    cut, g, blocked = cut_off(db, g)
    if not cut:
        return []
    cut = set(cut)
    out = []
    for sid in blocked:
        acc = plan.village_access(g, blocked - {sid})
        gain = sorted(v for v in cut if acc.get(v) is not None)
        if gain:
            s = g["segs"][sid]
            out.append({"segment": sid, "road": s["name"] or s["cls"], "bridge": s["bridge"],
                        "reconnects": gain, "n": len(gain)})
    out.sort(key=lambda x: -x["n"])
    return out[:top]


def why_closed(db, seg_id):
    rows = list(db.execute(
        "MATCH (s:Segment {id: $id}) OPTIONAL MATCH (s)<-[:ABOUT]-(r:Report)-[:BY]->(src:Source) "
        "RETURN s.status AS status, s.wc AS closed_weight, s.wo AS open_weight, count(r) AS reports, "
        "collect(DISTINCT src.kind) AS kinds", {"id": seg_id}))
    return rows[0] if rows else None


def find_reports(db, query, limit=5):
    """Full-text search over raw field reports (Relate FULLTEXT index + SEARCH clause)."""
    query = " ".join(query.split())
    if not query:
        return []
    try:
        return _search(db, query, limit)
    except Exception:
        # the full-text parser rejects stray operators like an unbalanced "("; retry with plain words
        plain = " ".join(w for w in "".join(c if c.isalnum() or c.isspace() else " " for c in query).split())
        return _search(db, plain, limit) if plain else []


def _search(db, query, limit):
    return list(db.execute(
        "MATCH (r:Report) SEARCH r IN (FULLTEXT INDEX report_text FOR $q LIMIT $n) SCORE AS score "
        "MATCH (r)-[:ABOUT]->(s:Segment), (r)-[:BY]->(src:Source) "
        "RETURN r.text AS text, src.kind AS source, s.id AS segment, s.status AS status, score ORDER BY score DESC",
        {"q": query, "n": limit}))
