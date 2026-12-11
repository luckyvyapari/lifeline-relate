"""Deterministic flood scenario + noisy field reports.

Ground truth: a road segment is flooded when its midpoint lies within the
flood corridor of a river (150 m; bridges 260 m). This is a SIMULATED event on
REAL OpenStreetMap geometry. Reports are generated from that truth with noise.
"""
import random
from .geo import Grid, hav

CORRIDOR_M = 150
BRIDGE_CORRIDOR_M = 260
PIN_RATE = 0.8

SOURCES = [
    # id, kind, reliability weight, independent group
    ("ctrl-room", "district control room", 1.5, "official"),
    ("police-1", "police patrol", 1.2, "official"),
    ("ndrf-1", "rescue team", 1.2, "official"),
    ("vol-a", "volunteer", 0.6, "citizen"),
    ("vol-b", "volunteer", 0.6, "citizen"),
    ("vol-c", "volunteer", 0.6, "citizen"),
    ("res-a", "resident WhatsApp", 0.4, "citizen"),
    ("res-b", "resident WhatsApp", 0.4, "citizen"),
    ("res-c", "resident WhatsApp", 0.4, "citizen"),
    ("news-1", "news ticker", 0.5, "media"),
]


def flooded_edges(edges, river_pts):
    g = Grid(0.005)
    for i, (la, lo) in enumerate(river_pts):
        g.add(i, la, lo)
    out = set()
    for e in edges:
        r = BRIDGE_CORRIDOR_M if e["bridge"] else CORRIDOR_M
        if g.within(e["lat"], e["lon"], r):
            out.add(e["id"])
    return out


def make_reports(edges, villages, truth, seed=7, noise=0.5):
    """Return list of text reports. noise in [0,1]: more rumours, fewer official."""
    rnd = random.Random(seed)
    vg = Grid(0.01)
    for v in villages:
        vg.add(v["name"], v["lat"], v["lon"])
    by_id = {e["id"]: e for e in edges}
    major = [e for e in edges if e["cls"] in ("trunk", "primary", "secondary", "tertiary") or e["bridge"]]
    reports, t = [], 0

    def where(e):
        r = vg.nearest(e["lat"], e["lon"], 3000)
        return r[0] if r else None

    def kind(e):
        return "bridge" if e["bridge"] else (e["name"] or e["cls"] + " road")

    def say(e, closed, src):
        w = where(e)
        if not w:
            return None
        verb = rnd.choice(["is under water", "is closed, water over the road", "is cut off"]) if closed \
            else rnd.choice(["is open again, vehicles passing", "is clear and passable", "water went down, open"])
        text = f"{kind(e)} near {w} {verb}"
        if rnd.random() < PIN_RATE:  # shared WhatsApp location pin, ~25 m GPS noise
            la = e["lat"] + rnd.gauss(0, 0.00018)
            lo = e["lon"] + rnd.gauss(0, 0.00018)
            text += f" \U0001F4CD{la:.5f},{lo:.5f}"
        return {"src": src, "t": 0, "text": text, "edge": e["id"], "closed": closed}

    P_REPORT = {"trunk": 0.85, "primary": 0.85, "secondary": 0.8, "tertiary": 0.7,
                "unclassified": 0.5, "residential": 0.4}
    truth_all = [by_id[i] for i in sorted(truth)]
    dry_major = [e for e in major if e["id"] not in truth]
    dry_minor = [e for e in edges if e["id"] not in truth and e["cls"] in ("residential", "unclassified")]
    rnd.shuffle(dry_major)
    rnd.shuffle(dry_minor)
    off = [s for s in SOURCES if s[3] == "official"]
    cit = [s for s in SOURCES if s[3] != "official"]
    # true closures: officials cover main roads, citizens everything
    for e in truth_all:
        p = P_REPORT.get(e["cls"], 0.4) * (1.0 if not e["bridge"] else 1.0)
        if rnd.random() > p:
            continue
        n = rnd.choice([1, 2, 2, 3])
        pool = (off if (e["cls"] in ("trunk", "primary", "secondary", "tertiary") or e["bridge"])
                and rnd.random() > noise * 0.8 else []) + cit
        for s in rnd.sample(pool, min(n, len(pool))):
            r = say(e, True, s[0])
            if r:
                reports.append(r)
    # rumours: a single weak citizen claims a dry road is closed
    for e in dry_major[:int(len(dry_major) * 0.12 * (0.4 + noise))] + dry_minor[:int(len(dry_minor) * 0.01 * (0.4 + noise))]:
        s = rnd.choice(cit)
        r = say(e, True, s[0])
        if r:
            reports.append(r)
    # stale: citizens said closed early, official later says open again
    for e in dry_major[500:500 + int(60 * (0.4 + noise))]:
        a = say(e, True, rnd.choice(cit)[0])
        b = say(e, False, rnd.choice(off)[0])
        if a and b:
            reports.extend([a, b])
    rnd.shuffle(reports)
    for i, r in enumerate(reports):
        r["t"] = 1000 + i
    return reports
