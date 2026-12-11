# Submission checklist and Devpost text

Hackathon: https://relate.devpost.com/ . **Deadline: Fri 11 Dec 2026, 6:00 PM PST = Sat 12 Dec 2026, 7:30 AM IST.**

## Requirements vs this repo (from the Official Rules, section 4, and the README template)

| Requirement | Where it is met | Status |
|---|---|---|
| Started on or after 11 Nov 2026, new project | First commit in this repo is dated Dec 2026; no earlier code reused | Met |
| Public GitHub repo | https://github.com/luckyvyapari/lifeline-relate (public) | Met |
| Repo topic `relate` | Added (plus `relate-neo4j-hackathon`) | Met |
| Project title and description | Text below | Met |
| Setup instructions a judge can run | README "Setup and run"; tested from a clean clone | Met |
| Demo: video up to 2 min, or working demo link, plus screenshots | `docs/lifeline-demo.mp4` (1:54), `docs/img/*.jpg`, `docs/map.html` | Met after upload (see below) |
| Video accessible without login or payment | Upload to YouTube as Unlisted or Public, or Loom public | Met: https://youtu.be/22F_lsRg4LQ |
| Video is your own work (filming, editing, graphics), music/images used with permission | No music, no third-party assets; made by the author's directed AI tooling | See note |
| Statement of Product capabilities, third-party tools, AI tools | README "Built with" | Met |
| LLM provider, model, and where a judge enters their key | README "LLM/provider note": no LLM is called; optional agent via MCP, key lives in the client | Met |
| No real keys committed | `.gitignore` covers tokens; repo has none | Met |
| Persistent Relate store | `stores/demo.rl` committed | Met |
| README answers "how are you using Relate, and why" (mode, why, what the graph models) | README "How it uses Relate" | Met |
| Disclose significant AI use | README "AI use and provenance" | Met |
| Individual or team of 1 to 4 | Individual | Met |

**Note on the video rule.** The rules say the video must be your own work. This video was produced by AI tooling at your direction and uses a Piper synthetic voice (CC0 `en_US-joe-medium`). That is disclosed in the README. If you want to be safe, record your own 90-second screen-share over `docs/map.html` and `python -m lifeline tour` and upload that instead; the script in `video/make_video.py` shows the narration to read.

## How to submit (about 10 minutes)

1. Done: repo https://github.com/luckyvyapari/lifeline-relate , live map https://luckyvyapari.github.io/lifeline-relate/map.html
2. Upload `docs/lifeline-demo.mp4` to YouTube (Unlisted is fine; no login needed to watch). Copy the URL.
3. Open https://relate.devpost.com/ , click **Join Hackathon** if it still shows (you are registered), then **Start a project** (My hackathon projects).
4. Fill the form with the text below. Add the repo URL, the video URL, and upload 3 images: `docs/img/map-truth.jpg`, `docs/img/map-trust-every-report.jpg`, `docs/img/map-lifeline.jpg`.
5. In "Built with" add: Relate, Cypher, Python, OpenStreetMap, MCP, Claude Code.
6. Preview, then **Submit**. You can edit until the deadline.

## Devpost text

**Project name:** Lifeline

**Tagline (one line):** An offline flood-response graph that lets AI agents say which villages are cut off, which route is safe, and why, from messy field reports.

**Inspiration**
In a flood the phone network fails and information arrives as scattered WhatsApp pins, radio calls and news tickers. Trust everything and one rumour closes a road forever; trust nothing and the truck drives into the water. AI agents make both worse by confidently inventing roads and double-booking crews.

**What it does**
Lifeline keeps the whole situation picture in one Relate graph built on real OpenStreetMap roads of the Chengannur and Pamba area in Kerala: 20,114 road segments, 109 villages, 166 hospitals, about 1,800 field reports. Each report links to a weighted source and to a road segment; a corroboration rule (latest word per source, weighted, official updates overrule) decides open, rumour or closed. Agents ask which villages have no route to a hospital, the best single repair, the safest route with "verify first" flags, and why a road is closed, with every answer carrying receipts. Dispatch is protected by a uniqueness constraint so two agents never send teams to the same village.

**How we built it with Relate**
Single `.rl` file (portable to a laptop or USB stick, no server). Geospatial `point.distance` and a point index match shared WhatsApp pins to segments; Cypher aggregation computes belief; transactions commit reports and belief together; a uniqueness constraint (`ActiveMission.village`) stops double dispatch (8 agents raced for 3 villages, exactly 3 won); FULLTEXT search over raw reports; Relate's own MCP server for agents with a bundled skill.

**Results (honest)**
Held-out, 15 runs, 1,635 village-runs: unsafe routes 255 with a normal map vs 135 with Lifeline (-47%), while wrongly cutting off 25 villages vs 109 for "trust every report" and wrongly closing 1,058 roads vs 11,257. About half of real flooded roads are never reported by anyone, so an oracle of reported floods still leaves 82 unsafe routes. The flood is simulated on real map geometry and the reports are generated; this is decision support, not an emergency system.

**Challenges:** getting free-text reports onto exact segments (75% linked exactly after adding pin resolution), and tuning the closing threshold without leaking test data (tuned on separate seeds).

**What we learned:** a graph earns its keep when the question is "is there still a way through", not just "what matches this text".

**What's next:** an LLM intake agent through MCP for real multilingual reports, population per village, boats and elevation.

**Built with:** Relate, Cypher, Python, MCP, OpenStreetMap, Claude Code

**AI use disclosure:** Claude Code (Claude Sonnet 5.5 / Opus 5.5) wrote the code, tests, evaluation harness, README and video script under the author's direction. No LLM is called at run time.

**Try it:** `git clone`, `pip install -r requirements.txt`, `python -m lifeline tour` (no API key, no network). Map: open `docs/map.html`.
