"""python -m lifeline <command>"""
import argparse, json, os, sys
from . import evaluate, ask, plan, belief, dispatch, viz, store


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lifeline")
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build", help="build stores/demo.rl from data/ (seed 7, noise 0.5)")
    b.add_argument("--out", default="stores/demo.rl"); b.add_argument("--seed", type=int, default=7)
    b.add_argument("--noise", type=float, default=0.5)
    sp.add_parser("tour", help="60-second tour on the committed demo store (no API key)")
    r = sp.add_parser("route"); r.add_argument("village")
    sp.add_parser("repair")
    w = sp.add_parser("why"); w.add_argument("segment", type=int)
    sp.add_parser("map", help="write docs/map.html")
    q = sp.add_parser("search", help="full-text search over field reports"); q.add_argument("query", nargs="+")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        j, e, pl, rv = evaluate.load_inputs()
        if os.path.exists(a.out):
            os.remove(a.out)
        _, db, *_ = evaluate.run_one(j, e, pl, rv, a.seed, a.noise, thresholds=(belief.DEFAULT_THRESHOLD,),
                                     path=a.out, keep=True)
        db.execute(belief.PROPAGATE)
        dispatch.setup(db)
        db.close()
        print("built", a.out)
        return
    if a.cmd == "map":
        print(viz.build())
        return
    db = store.open_db("stores/demo.rl", read_only=True)
    g = plan.load(db)
    if a.cmd == "tour":
        tour(db, g)
    elif a.cmd == "route":
        print(json.dumps(ask.route(db, a.village, g), indent=1, ensure_ascii=False))
    elif a.cmd == "repair":
        print(json.dumps(ask.best_repair(db, g), indent=1, ensure_ascii=False))
    elif a.cmd == "why":
        info = ask.why_closed(db, a.segment)
        if not info or info["status"] is None:
            print(f"no segment with id {a.segment} (ids run 0..{len(g['segs']) - 1})")
            return
        print(json.dumps(info, indent=1, default=str))
        for rc in belief.receipts(db, a.segment):
            print(" -", rc)
    elif a.cmd == "search":
        hits = ask.find_reports(db, " ".join(a.query))
        if not hits:
            print("no matching reports")
        for r in hits:
            print(f"{r['score']:.2f}  [{r['status']}] seg {r['segment']}  ({r['source']})  {r['text']}")


def tour(db, g):
    from collections import Counter
    print("== 1. What is in the graph")
    for q in ("MATCH (s:Segment) RETURN count(s) AS road_segments", "MATCH (v:Village) RETURN count(v) AS villages",
              "MATCH (h:Hospital) RETURN count(h) AS hospitals", "MATCH (r:Report) RETURN count(r) AS field_reports"):
        print("  ", list(db.execute(q))[0])
    print("== 2. Belief state:", dict(Counter(s["status"] for s in g["segs"].values())))
    cut, g, blocked = ask.cut_off(db, g)
    print(f"== 3. Villages with NO passable route to any hospital ({len(cut)}):", ", ".join(cut))
    print("== 4. Best single repair (reopen ONE closed segment):")
    for x in ask.best_repair(db, g, 3):
        print(f"   segment {x['segment']} ({x['road']}{', bridge' if x['bridge'] else ''}) reconnects {x['n']}: {', '.join(x['reconnects'])}")
    v = cut[0] if cut else "Chengannur"
    print(f"== 5. Why is a road near {v} closed? (receipts)")
    near = list(db.execute(
        "MATCH (v:Village {name: $v}), (s:Segment {status: 'closed'}) "
        "WITH s, point.distance(s.loc, v.loc) AS d ORDER BY d LIMIT 1 RETURN s.id AS id, s.name AS name, d", {"v": v}))
    if near:
        print(f"   segment {near[0]['id']} '{near[0]['name'] or 'unnamed'}' {near[0]['d']:.0f} m away")
        for rc in belief.receipts(db, near[0]["id"])[:4]:
            print(f"    - [{rc['kind']}, weight {rc['w']}] {'CLOSED' if rc['closed'] else 'open'}: {rc['text']}")
    print("== 6. Route from a village, with 'verify first' flags:")
    print("  ", json.dumps(ask.route(db, "Chengannur", g, with_receipts=False), ensure_ascii=False))


if __name__ == "__main__":
    main()
