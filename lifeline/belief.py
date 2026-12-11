"""Corroboration rule, evaluated in Cypher over the report graph.

Each source's LATEST word about a segment counts once. Weights come from
(:Source {weight}). closed if weight(closed) >= 0.8 and > weight(open);
rumor if 0 < weight(closed) < 0.8; open otherwise. An official's later
'open' outweighs earlier citizen 'closed' claims.
"""
DEFAULT_THRESHOLD = 0.8

LATEST = (
    "MATCH (rep:Report)-[:ABOUT]->(s:Segment), (rep)-[:BY]->(src:Source) "
    "WITH s, src, rep ORDER BY rep.t DESC "
    "WITH s, src, head(collect(rep)) AS last "
    "WITH s, sum(CASE WHEN last.closed THEN src.weight ELSE 0.0 END) AS wc, "
    "sum(CASE WHEN last.closed THEN 0.0 ELSE src.weight END) AS wo, "
    "count(*) AS n "
)


PROPAGATE = (
    "MATCH (s:Segment {status: 'rumor'})-[:FROM|TO]->(j:Junction)<-[:FROM|TO]-(n:Segment {status: 'closed'}) "
    "WHERE s.id <> n.id AND ((s.name <> '' AND s.name = n.name) OR s.bridge OR n.bridge) "
    "WITH DISTINCT s SET s.status = 'closed', s.via = 'neighbour'"
)


def update(db, threshold=DEFAULT_THRESHOLD, propagate=True):
    db.autocommit = False
    try:
        db.execute("MATCH (s:Segment) SET s.status = 'open', s.wc = 0.0, s.wo = 0.0")
        db.execute(LATEST + "SET s.wc = wc, s.wo = wo, s.status = "
                   "CASE WHEN wc >= $t AND wc > wo THEN 'closed' "
                   "WHEN wc > 0 AND wc > wo THEN 'rumor' ELSE 'open' END", {"t": threshold})
        if propagate:  # a flood is contiguous: a closed segment lifts rumours on the same road / bridge approach
            db.execute(PROPAGATE)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.autocommit = True


def status_map(db):
    return {r["id"]: r["st"] for r in db.execute("MATCH (s:Segment) RETURN s.id AS id, s.status AS st")}


def receipts(db, seg_id):
    return list(db.execute(
        "MATCH (rep:Report)-[:ABOUT]->(s:Segment {id: $id}), (rep)-[:BY]->(src:Source) "
        "RETURN rep.text AS text, rep.closed AS closed, rep.t AS t, src.id AS src, src.kind AS kind, src.weight AS w "
        "ORDER BY rep.t", {"id": seg_id}))
