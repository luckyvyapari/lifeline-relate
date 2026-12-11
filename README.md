# Lifeline

**An offline flood-response graph that lets AI agents answer "which villages are cut off, what route is safe, and why do we believe it?" from messy field reports, and never send two teams to the same place.**

Built for the **Relate by Neo4j Hackathon** ("Context, connected"). One Relate file, no server, no API key needed for any of the demos below.

| Ground truth (simulated flood) | "Trust every report" | **Lifeline** |
|---|---|---|
| ![truth](docs/img/map-truth.jpg) 7 villages really cut off | ![trust](docs/img/map-trust-every-report.jpg) 13 declared cut off (**7 wrongly**, 1 missed), 736 roads wrongly closed | ![lifeline](docs/img/map-lifeline.jpg) 6 declared cut off (**1 wrongly**, 2 missed), "verify first" rumours in amber |

**Live map:** https://luckyvyapari.github.io/lifeline-relate/map.html (also [`docs/map.html`](docs/map.html), works offline, no tiles). Switch between the four views of the same flood.

## Demo video (1 min 54 s)

**Watch on YouTube:** https://youtu.be/22F_lsRg4LQ

File in the repo: [`docs/lifeline-demo.mp4`](docs/lifeline-demo.mp4): problem, graph model, judge tour, the three map views, held-out results, agent receipts and the dispatch race. Every number and screen in it comes from this repo (`video/make_video.py` regenerates it; the narration is synthesised with Piper and the CC0 `en_US-joe-medium` voice, no music, no third-party images).

## Use case

In a flood, phone networks fail and information arrives as fragments: a WhatsApp pin from a resident, a police patrol call, a news ticker, an official "bridge open again". Two failure modes cost lives:

1. **Trusting everything.** A single rumour closes a road forever; stale reports pile up; the planner declares villages cut off that are reachable and sends boats the long way round.
2. **Trusting nothing.** A normal routing map ignores the water and sends the truck through it.

Agents make both worse: an LLM summarising raw messages will confidently invent roads and double-book crews.

**The relationships that matter** are not in any single message: *report -> segment*, *report -> source (and how much to believe it)*, *segment -> junction -> segment* (is there still a way through?), *village -> hospital*, *mission -> village* (has someone already been sent?). That is a graph, and the answer to every operational question is a path in it.

Lifeline keeps the situation picture in one Relate graph on real OpenStreetMap roads of the Chengannur-Pamba area in Kerala (the Pamba river basin, the 2018 flood region): **16,822 junctions, 20,114 road segments (685 bridge segments), 109 villages, 166 hospitals, ~1,800 field reports.**

> **Honesty box.** The flood is a *simulated* event on *real* map geometry: a road segment is flooded when it lies in a river-corridor buffer around the Pamba, Achenkovil, Manimala and Varattar rivers (150 m, bridges 260 m). The field reports are *generated* from that truth with realistic noise (rumours, stale reports, duplicated sources, 25 m GPS error on shared pins, ~20% of reports without a pin). This lets us measure against a known truth, which real disasters never give you. It is a decision-support prototype, not a certified emergency system.

## What agents can do with it

| Ask | How Relate answers | Receipts |
|---|---|---|
| Which villages have no passable route to any hospital? | reachability over open segments | the cut set, per village |
| Safe route for village X? | weighted route over the segment graph | "verify first" flags on rumoured segments |
| Which ONE repair reconnects the most villages? | re-run reachability with each closed segment reopened | reconnected villages per repair |
| Why is this road marked closed? | `Report -[:BY]-> Source` paths | every report, source kind, weight |
| Anything reported about bridges near Chengannur? | `FULLTEXT INDEX` + `SEARCH` over raw reports | matching reports + their segment status |
| Send team to village X | transactional `ActiveMission` with a uniqueness constraint | exactly one agent wins; the others are told "taken" |

An agent drives all of this through **Relate's own MCP server** (`relate serve --mcp`) using the bundled skill [`skills/lifeline/SKILL.md`](skills/lifeline/SKILL.md). [`docs/agent-session.md`](docs/agent-session.md) shows a real session.

## How it uses Relate

- **Mode: single file** (`stores/demo.rl`, committed).
- **Why this mode:** the whole situation picture is *one portable file*. In the field it can be copied to a laptop, a phone or a USB stick and opened with no server and no network. Judges can open it directly. (The browser map is a static export of the same graph.)
- **What the graph models:**

```
(:Report {text,t,closed})-[:BY]->(:Source {kind,weight,grp})
(:Report)-[:ABOUT {conf}]->(:Segment {id,name,cls,bridge,secs,status,wc,wo,loc: point})
(:Segment)-[:FROM|TO]->(:Junction {id,loc: point})
(:Village|:Hospital {name,loc: point})-[:AT]->(:Junction)
(:ActiveMission {village UNIQUE})-[:TO]->(:Village)
```

Relate features that carry the use case (not decoration):

| Relate feature | Where it is used |
|---|---|
| **`point()` + `point.distance()` + POINT INDEX** | resolving a shared WhatsApp pin (+/-25 m) to the right road segment; "closed roads within 3 km of a village" ([`lifeline/intake.py`](lifeline/intake.py)) |
| **Cypher aggregation over the report graph** | the corroboration rule: each source's *latest* word counts once, weighted; closed / rumour / open ([`lifeline/belief.py`](lifeline/belief.py)) |
| **Graph pattern `-[:FROM\|TO]->` propagation** | a closed segment lifts rumours on adjacent segments of the same road/bridge (floods are contiguous) |
| **Transactions** | intake commits reports + belief update atomically (rollback on error); dispatch claim is one transaction |
| **Uniqueness constraint** | `ActiveMission.village IS UNIQUE`: with 8 agents racing over HTTP, exactly one claim per village wins ([`scripts/dispatch_race.py`](scripts/dispatch_race.py)) |
| **FULLTEXT index + `SEARCH`** | natural-language lookup over raw field reports |
| **MCP server** (`relate serve --mcp`) | agents read with `read_cypher`, propose with `write_cypher`; no custom server |
| **Python in-process (`relate-db`)** | the whole pipeline runs embedded; 20k segments load in under a second |
| **HTTP Query API** | the multi-agent dispatch race |

Not used, on purpose: the vector index. There is no embedding model here and no honest need for one; we did not bolt it on.

## Results

Held-out evaluation: **15 runs** (seeds 1-5 x report-noise 0.3/0.5/0.7) x 109 villages = **1,635 village-runs**, **105 of which are truly cut off**. The closing threshold (0.8) was tuned on *different* seeds (101-102). Reproduce: `python run_eval.py && python summarize_eval.py` (about 3 minutes).

"Unsafe route" = the planner's route to the nearest hospital crosses a segment that is *really* flooded.

| Planner | Unsafe routes | Villages wrongly declared cut off | Real cut-offs missed | Roads wrongly closed | Mean detour vs best safe route |
|---|---|---|---|---|---|
| Static map (ignores reports) | 255 | 0 | 105 | 0 | 1.00x |
| Trust every report | **98** | **109** | 26 | **11,257** | **1.63x** |
| Lifeline (corroborated) | 145 | 20 | 48 | 859 | 1.05x |
| Lifeline + graph propagation | 135 | 25 | 47 | 1,058 | 1.05x |
| Oracle (knows every flood that was ever reported) | 82 | 0 | 37 | 0 | 1.00x |

**How to read this honestly.**

- Lifeline cuts unsafe routes by **47% vs a normal map** (255 -> 135) while keeping routes **1.05x** of the best, and wrongly cuts off **about 4x fewer villages than trusting every report** (25 vs 109) with 10x fewer wrongly closed roads.
- "Trust every report" does produce fewer unsafe routes (98) -- by closing 11,257 roads that are not flooded. That is not safe, it is paralysis: 63% longer routes and 109 villages told "you cannot be reached".
- Even a perfect oracle of *reported* floods leaves 82 unsafe routes, because roughly half of the real flooded segments are **never reported by anyone**. The graph cannot know what nobody said. That is the floor.
- The closing threshold is a dial, not a free lunch:

| Closing threshold | Unsafe routes | Wrongly cut off | Roads wrongly closed | Mean detour |
|---|---|---|---|---|
| 0.4 | 104 | 100 | 10,650 | 1.60x |
| 0.6 | 137 | 46 | 5,010 | 1.25x |
| **0.8 (default)** | 145 | 20 | 859 | 1.05x |
| 1.0 | 162 | 15 | 701 | 1.03x |
| 1.2 | 187 | 10 | 388 | 1.02x |

- Intake (rule-based, no LLM) links **75%** of reports to the exact segment; the rest attach to a neighbouring segment of the same road. This is the main place a better parser (an LLM agent through MCP) would help.
- Graph propagation is a modest win (-10 unsafe) at a cost (+5 false cut-offs, +199 wrong closures). We report it as a separate row instead of folding it into the headline.

## Setup and run

Prerequisites: Python 3.10+ (tested 3.14), macOS or Linux. **No API key, no network needed.** Optional: the `relate` CLI.

```bash
git clone https://github.com/luckyvyapari/lifeline-relate && cd lifeline-relate
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt            # relate-db (Python wheel, embedded), pytest

python -m lifeline tour                    # 60-second tour on the committed store
open docs/map.html                         # the four views (or xdg-open)
python -m pytest -q                        # 12 tests on a tiny hand-made graph
```

What the tour prints (from the committed `stores/demo.rl`): graph size, belief state (18,928 open / 751 rumour / 435 closed), the 6 villages with no passable route, the best single repair, the receipts behind a closure, and a route with "verify first" flags.

More:

```bash
python -m lifeline route Chengannur        # JSON route + hospital + rumours to verify
python -m lifeline repair                  # which ONE closed segment reconnects the most villages
python -m lifeline why 611                 # why is segment 611 closed? every report + source
python -m lifeline search bridge Chengannur # full-text search over raw field reports
python scripts/dispatch_race.py            # 8 agents x 3 villages over Relate's HTTP API (needs `relate` on PATH)
python -m lifeline build                   # rebuild stores/demo.rl from data/ (seed 7, noise 0.5)
```

Use it from an agent (Relate's MCP server, read-only):

```bash
curl -sSfL https://relatedb.ai/install.sh | bash          # installs `relate`
relate serve -d stores/demo.rl --read-only --mcp stdio    # point your MCP client at this command
# then give the agent skills/lifeline/SKILL.md
```

Or query the store directly:

```bash
relate -d stores/demo.rl --read-only "MATCH (s:Segment {status:'closed'}) RETURN s.name, s.bridge LIMIT 5"
```

**LLM/provider note (judges supply keys):** nothing in this repo calls an LLM. The intake parser is rule-based so everything is reproducible without a key. To drive Lifeline with an agent, connect any MCP-capable client (we used Claude Code with Claude Sonnet 5.5 while building and for the session in `docs/agent-session.md`); the key lives in *that client*, not in this repo.

## Where the data lives

| Path | What |
|---|---|
| `stores/demo.rl` | **The persistent Relate store** (single file): the full graph + reports + belief state, seed 7, noise 0.5 |
| `data/*.json` | Raw OpenStreetMap extract (roads, villages, hospitals, rivers) for the Chengannur bbox, 9.25-9.45 N, 76.45-76.70 E |
| `results/eval.json` | Raw per-run held-out results behind the tables above |
| `docs/map.html` | Self-contained offline map exported from the store |
| `skills/lifeline/SKILL.md` | The agent skill (schema, rules, queries) |

`scripts/fetch_data.py` re-downloads the OSM extract (public Overpass mirrors; the main `overpass-api.de` instance may rate-limit).

## Limitations

- The flood and the reports are simulated; real reports will be messier and real intake needs a language-capable parser (an LLM through MCP is the obvious swap-in; `intake.propose()` is the commit path).
- Travel times use road-class speed assumptions; no live traffic, no elevation, no boats. The "which repair" query is one-at-a-time, not an optimal repair plan.
- About half of real flooded segments are never reported; no method can fix that.
- Relate holds the whole graph in memory and allows one writer per file. That fits a district (20k segments loads in under a second), not a country.
- Weighted routing (Dijkstra) is done in Python over graph data pulled from Relate, because Relate's `shortestPath` is hop-count. Reachability, belief, geo-matching, search and the dispatch lock run inside Relate.
- Population per village is not in OpenStreetMap for most places, so "villages reconnected" counts villages, not people.

## Built with

| Kind | What |
|---|---|
| Product capabilities | Relate 1.6.0: embedded single-file store, Cypher, `point()`/`point.distance()` + POINT INDEX, FULLTEXT INDEX + `SEARCH`, uniqueness constraint, transactions, MCP server (`read_cypher`/`write_cypher`), HTTP Query API, Python `relate-db` |
| Third-party data | OpenStreetMap roads, villages, hospitals and rivers (ODbL) via a public Overpass mirror |
| Third-party tools | Python 3, Pillow + ffmpeg + Piper TTS (GPL-3.0, run as an offline tool to synthesise the narration; not part of this repo's code) with the CC0 `en_US-joe-medium` voice (video only), pytest |
| AI tools | Claude Code (Claude Sonnet 5.5 / Opus 5.5) wrote the code, tests, evaluation harness, README and video script under the author's direction. No LLM or paid service is called at run time. |

## AI use and provenance

- Built in a single Claude Code session (Claude Sonnet 5.5 / Opus 5.5): code, tests, evaluation harness and this README were written by the AI under the author's direction; the author owns the design decisions and the review.
- No code reused from any pre-existing project. All code in this repository was written during the contest period.
- Map data (c) OpenStreetMap contributors, ODbL. See [NOTICE](NOTICE). Relate is Apache-2.0 (c) Neo4j, Inc.; this project is not endorsed by Neo4j.
- License: MIT.
