---
name: lifeline
description: Answer flood-response questions (which villages are cut off, safe routes to a hospital, which single repair reconnects the most villages, why a road is marked closed) from the Lifeline graph in Relate. Use when asked about flooded roads, field reports, cut-off villages or dispatch.
---

# Lifeline for agents

The store is a Relate graph (`stores/demo.rl`). Query it with `relate` (CLI) or the Relate MCP tools
(`get_schema`, `read_cypher`, `write_cypher`). Never guess a road status: ask the graph, and quote the
receipts it returns.

## Schema
(:Segment {id, name, cls, bridge, len_m, secs, status: open|rumor|closed, wc, wo, loc})-[:FROM|TO]->(:Junction)
(:Village|:Hospital)-[:AT]->(:Junction), (:Report {text, t, closed})-[:ABOUT {conf}]->(:Segment),
(:Report)-[:BY]->(:Source {kind, weight, grp}), (:ActiveMission {village UNIQUE})-[:TO]->(:Village)

## Rules
1. `closed` = corroborated (source weights >= 0.8, and more than the "open" weight). Treat as impassable.
2. `rumor` = reported by weak/single sources. Do NOT block; tell the human "verify first" and show the receipts.
3. Always give the receipts: the reports and their sources behind a status.
4. Writing: new field reports are PROPOSED with `write_cypher` (CREATE a :Report with :BY and :ABOUT).
   Then run the belief update (see `lifeline/belief.py`). Never set `Segment.status` by hand.
5. Dispatch: create `:ActiveMission` for a village. If the uniqueness constraint fires, another agent already
   has it: pick the next village, do not retry.

## Useful queries
Why is this road closed?
```cypher
MATCH (s:Segment {id: $id})<-[:ABOUT]-(r:Report)-[:BY]->(src:Source)
RETURN r.text, r.closed, src.kind, src.weight ORDER BY r.t
```
Closed roads within 3 km of a village (geospatial):
```cypher
MATCH (v:Village {name: $v}), (s:Segment {status: 'closed'})
WITH v, s, point.distance(s.loc, v.loc) AS d WHERE d < 3000
RETURN s.name, s.bridge, d ORDER BY d LIMIT 20
```
Rumours the human should verify first:
```cypher
MATCH (s:Segment {status: 'rumor'}) RETURN s.id, s.name, s.wc ORDER BY s.wc DESC LIMIT 20
```

Search raw reports (full-text index):
```cypher
MATCH (r:Report) SEARCH r IN (FULLTEXT INDEX report_text FOR 'bridge Chengannur' LIMIT 5) SCORE AS score
MATCH (r)-[:ABOUT]->(s:Segment) RETURN r.text, s.id, s.status, score ORDER BY score DESC
```
