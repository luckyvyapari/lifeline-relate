"""Fast tests on a tiny hand-made graph (no OSM data needed)."""
import pytest
from lifeline import store, intake, belief, plan, dispatch, scenario


def tiny(tmp_path):
    # A --s0-- B --s1(bridge,"Pamba Bridge")-- C --s2-- H(hospital at A) ; village V at C
    juncs = {1: (9.30, 76.60), 2: (9.31, 76.60), 3: (9.32, 76.60), 4: (9.30, 76.61)}
    edges = [
        dict(id=0, a=1, b=2, cls="primary", name="Main Rd", bridge=False, len=1100.0, secs=80.0, lat=9.305, lon=76.60, way=1),
        dict(id=1, a=2, b=3, cls="primary", name="", bridge=True, len=1100.0, secs=80.0, lat=9.315, lon=76.60, way=2),
        dict(id=2, a=1, b=4, cls="residential", name="Back Rd", bridge=False, len=1100.0, secs=300.0, lat=9.300, lon=76.605, way=3),
        dict(id=3, a=4, b=3, cls="residential", name="Back Rd", bridge=False, len=2400.0, secs=300.0, lat=9.31, lon=76.605, way=3),
    ]
    places = {"villages": [{"name": "Kara", "lat": 9.32, "lon": 76.60, "kind": "village", "junction": 3}],
              "hospitals": [{"name": "Gen Hosp", "lat": 9.30, "lon": 76.60, "junction": 1}]}
    db = store.open_db(str(tmp_path / "t.rl"))
    store.build(db, juncs, edges, places, scenario.SOURCES)
    return db


def test_parse_with_pin():
    p = intake.parse("bridge near Kara is under water \U0001F4CD9.31500,76.60000")
    assert p["what"] == "bridge" and p["where"] == "Kara" and p["closed"] and p["pin"] == (9.315, 76.6)


def test_parse_open_update():
    p = intake.parse("Main Rd near Kara is open again, vehicles passing")
    assert p["closed"] is False and p["pin"] is None


def test_pin_resolves_to_bridge_segment(tmp_path):
    db = tiny(tmp_path)
    hit = intake.resolve(db, intake.parse("bridge near Kara is cut off \U0001F4CD9.31510,76.60005"), {})
    assert hit["seg"] == 1


def test_single_weak_source_is_rumour_two_sources_close(tmp_path):
    db = tiny(tmp_path)
    r = [{"src": "res-a", "t": 1, "text": "bridge near Kara is cut off \U0001F4CD9.31500,76.60000"}]
    intake.propose(db, r); belief.update(db, propagate=False)
    assert belief.status_map(db)[1] == "rumor"
    intake.propose(db, [{"src": "vol-a", "t": 2, "text": "bridge near Kara is under water \U0001F4CD9.31500,76.60000"}])
    belief.update(db, propagate=False)
    assert belief.status_map(db)[1] == "closed"  # 0.4 + 0.6 >= 0.8


def test_official_open_overrules_citizen_closure(tmp_path):
    db = tiny(tmp_path)
    intake.propose(db, [
        {"src": "vol-a", "t": 1, "text": "bridge near Kara is under water \U0001F4CD9.31500,76.60000"},
        {"src": "vol-b", "t": 2, "text": "bridge near Kara is under water \U0001F4CD9.31500,76.60000"},
        {"src": "ctrl-room", "t": 3, "text": "bridge near Kara is clear and passable \U0001F4CD9.31500,76.60000"},
    ])
    belief.update(db, propagate=False)
    assert belief.status_map(db)[1] == "open"


def test_route_detours_around_closed_bridge_and_cutoff_when_both_closed(tmp_path):
    db = tiny(tmp_path)
    g = plan.load(db)
    assert plan.village_access(g, set())["Kara"]["secs"] == 160
    assert plan.village_access(g, {1})["Kara"]["secs"] == 600      # back road
    assert plan.village_access(g, {1, 3})["Kara"] is None          # cut off


def test_dispatch_is_exclusive(tmp_path):
    db = tiny(tmp_path)
    dispatch.setup(db)
    assert dispatch.claim(db, "agent-1", "Kara") is True
    assert dispatch.claim(db, "agent-2", "Kara") is False
    assert list(db.execute("MATCH (m:ActiveMission) RETURN count(m) AS n"))[0]["n"] == 1


def test_receipts_list_sources(tmp_path):
    db = tiny(tmp_path)
    intake.propose(db, [{"src": "police-1", "t": 1, "text": "bridge near Kara is cut off \U0001F4CD9.31500,76.60000"}])
    rc = belief.receipts(db, 1)
    assert rc[0]["kind"] == "police patrol" and rc[0]["closed"] is True
