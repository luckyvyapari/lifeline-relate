# A real agent session through Relate's MCP server

An AI agent (Claude, in Claude Code) was given the skill in `skills/lifeline/SKILL.md` and Relate's MCP server
(`relate serve -d stores/demo.rl --read-only --mcp 7495`). Below are the actual tool calls and results.
No other tools were used for these answers. (This is a transcript of calls and results, not a benchmark.)

**Question:** *Which villages are near the closed road "Thattarambalam - Thrikkunnappuzha Road", and should we send a
rescue truck to Karippuzha? Show the reports behind the road status.*

### Call 1: `read_cypher` (geospatial)
```cypher
MATCH (s:Segment {status:'closed', name:'Thattarambalam - Thrikkunnappuzha Road'})
MATCH (v:Village) WITH v, min(point.distance(s.loc, v.loc)) AS d WHERE d < 4000
RETURN v.name AS village, round(d) AS metres ORDER BY d LIMIT 6
```
Result: Karippuzha 5 m, Thattarambalam 1,784 m, Mavelikkara 3,848 m.

### Call 2: `read_cypher` (receipts)
```cypher
MATCH (r:Report)-[:ABOUT]->(s:Segment {id: 611}), (r)-[:BY]->(src:Source)
RETURN src.kind, src.weight, r.closed, r.text ORDER BY r.t
```
Result: 5 reports, all "closed": news ticker (0.5) x2, volunteer (0.6) x2, resident WhatsApp (0.4), two of them with map pins.

### Call 3: `read_cypher` (belief state)
```cypher
MATCH (s:Segment {id: 611}) RETURN s.status, s.wc, s.wo
```
Result: `closed`, closed weight 1.5, open weight 0.0.

### Answer the skill requires the agent to give
> Segment **611** is **closed**: five reports from three independent kinds of source (news ticker, volunteer, resident), total closed
> weight 1.5 against 0.0 open (threshold 0.8). Karippuzha is 5 m from it. Do not route through it. Check the graph's route answer
> for Karippuzha before dispatching a truck (the village is in the "no passable route" list for this scenario); a boat or a
> detour team is the right asset. Claim the mission through the uniqueness-constrained `ActiveMission` so no other agent sends a duplicate.
