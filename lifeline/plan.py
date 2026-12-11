"""Route planning on the graph held in Relate. Travel time = segment secs (speed by road class)."""
import heapq


def load(db):
    """Pull the road graph out of Relate with plain Cypher."""
    segs = list(db.execute(
        "MATCH (s:Segment)-[:FROM]->(a:Junction), (s)-[:TO]->(b:Junction) "
        "RETURN s.id AS id, a.id AS a, b.id AS b, s.secs AS secs, s.status AS status, "
        "s.bridge AS bridge, s.name AS name, s.cls AS cls"))
    vill = list(db.execute("MATCH (v:Village)-[:AT]->(j:Junction) RETURN v.name AS name, j.id AS j"))
    hosp = list(db.execute("MATCH (h:Hospital)-[:AT]->(j:Junction) RETURN h.name AS name, j.id AS j"))
    adj = {}
    for s in segs:
        adj.setdefault(s["a"], []).append((s["b"], s["id"], s["secs"]))
        adj.setdefault(s["b"], []).append((s["a"], s["id"], s["secs"]))
    return {"segs": {s["id"]: s for s in segs}, "adj": adj, "vill": vill, "hosp": hosp}


def dijkstra(g, blocked, penalty=None):
    """Multi-source from every hospital. Returns dist, pred (junction -> (prev, seg)), nearest hospital."""
    dist, pred, owner, pq = {}, {}, {}, []
    for h in g["hosp"]:
        if h["j"] not in dist:
            dist[h["j"]] = 0.0
            owner[h["j"]] = h["name"]
            heapq.heappush(pq, (0.0, h["j"]))
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e18):
            continue
        for v, sid, w in g["adj"].get(u, ()):
            if sid in blocked:
                continue
            nd = d + w * (penalty.get(sid, 1.0) if penalty else 1.0)
            if nd < dist.get(v, 1e18):
                dist[v] = nd
                pred[v] = (u, sid)
                owner[v] = owner[u]
                heapq.heappush(pq, (nd, v))
    return dist, pred, owner


def path_segments(pred, j):
    out = []
    while j in pred:
        j, sid = pred[j]
        out.append(sid)
    return out


def village_access(g, blocked, penalty=None):
    dist, pred, owner = dijkstra(g, blocked, penalty)
    res = {}
    for v in g["vill"]:
        j = v["j"]
        if j in dist:
            res[v["name"]] = {"secs": dist[j], "hospital": owner[j], "path": path_segments(pred, j)}
        else:
            res[v["name"]] = None
    return res
