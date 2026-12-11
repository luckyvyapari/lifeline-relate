"""Scored comparison of planners against the simulated ground truth."""
import os, statistics, tempfile
from concurrent.futures import ProcessPoolExecutor
from . import osm, scenario, store, intake, belief, plan

POLICY_ORDER = ["static map (no reports)", "trust every report", "Lifeline (corroborated)",
                "Lifeline + graph propagation", "oracle (knows every reported flood)"]


def load_inputs(data="data"):
    j, e = osm.load_roads(f"{data}/roads.json")
    pl = osm.load_places(f"{data}/poi.json")
    rv = osm.load_rivers(f"{data}/water.json")
    pl["villages"] = osm.snap(pl["villages"], j)
    pl["hospitals"] = osm.snap(pl["hospitals"], j)
    return j, e, pl, rv


def score(g, truth, ref, blocked):
    acc = plan.village_access(g, blocked)
    unsafe = false_cut = missed = 0
    detour = []
    for v, a in acc.items():
        t = ref[v]
        bad = a is not None and any(s in truth for s in a["path"])
        unsafe += bad
        false_cut += a is None and t is not None
        missed += t is None and a is not None
        if a is not None and t is not None and not bad and t["secs"] > 0:
            detour.append(a["secs"] / t["secs"])
    return {"unsafe_routes": unsafe, "false_cutoffs": false_cut, "missed_cutoffs": missed,
            "closed_ok": len(blocked & truth), "wrongly_closed": len(blocked - truth),
            "detour": round(statistics.mean(detour), 3) if detour else None}


def run_one(j, e, pl, rv, seed, noise, thresholds=(1.0,), path=None, keep=False):
    truth = scenario.flooded_edges(e, rv)
    reps = scenario.make_reports(e, pl["villages"], truth, seed, noise)
    path = path or os.path.join(tempfile.mkdtemp(), "eval.rl")
    db = store.open_db(path)
    store.build(db, j, e, pl, scenario.SOURCES)
    stats = intake.propose(db, reps)
    any_closed = {r["id"] for r in db.execute(
        "MATCH (rep:Report {closed: true})-[:ABOUT]->(s:Segment) RETURN DISTINCT s.id AS id")}
    out = {"seed": seed, "noise": noise, "intake": stats, "n_truth": len(truth), "by_threshold": {}}
    g = None
    for th in thresholds:
        belief.update(db, th, propagate=False)
        if g is None:
            g = plan.load(db)
            ref = plan.village_access(g, truth)
            out["villages"] = len(g["vill"])
            out["truly_cut_off"] = sum(1 for v in ref.values() if v is None)
            reported_true = truth & {r["edge"] for r in reps if r["closed"]}
        status = belief.status_map(db)
        closed = {i for i, s in status.items() if s == "closed"}
        db.execute(belief.PROPAGATE)
        closed2 = {i for i, s in belief.status_map(db).items() if s == "closed"}
        out["by_threshold"][th] = {
            "static map (no reports)": score(g, truth, ref, set()),
            "trust every report": score(g, truth, ref, any_closed),
            "Lifeline (corroborated)": score(g, truth, ref, closed),
            "Lifeline + graph propagation": score(g, truth, ref, closed2),
            "oracle (knows every reported flood)": score(g, truth, ref, reported_true),
        }
    if keep:
        return out, db, g, truth, reps
    db.close()
    return out


def _job(args):
    seed, noise, thresholds = args
    j, e, pl, rv = load_inputs()
    return run_one(j, e, pl, rv, seed, noise, thresholds)


def run_many(seeds, noises, thresholds=(1.0,), workers=4):
    jobs = [(s, n, thresholds) for s in seeds for n in noises]
    with ProcessPoolExecutor(workers) as ex:
        return list(ex.map(_job, jobs))
