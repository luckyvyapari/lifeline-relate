"""Builds docs/lifeline-demo.mp4 from real outputs + screenshots in this repo.
Pillow draws the scenes, a TTS voice narrates, ffmpeg assembles. No music, no third-party assets.
Voice: Piper (open source neural TTS, GPL-3.0, used as an external tool) when PIPER_PYTHON + PIPER_MODEL are set, e.g.
  pip install piper-tts && python -m piper.download_voices en_US-joe-medium
  PIPER_PYTHON=/path/to/venv/bin/python PIPER_MODEL=/path/to/en_US-joe-medium python video/make_video.py
otherwise the macOS `say` voice (Samantha). Run from repo root (needs ffmpeg, Pillow)."""
import os, subprocess, json
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
B = "video/build"
os.makedirs(B, exist_ok=True)
INK, GREY, BLUE, RED, GREEN, AMBER, BG, CARD = (29,29,31), (110,110,115), (0,113,227), (215,0,21), (36,138,61), (183,92,0), (255,255,255), (245,245,247)
F = lambda s, bold=False: ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", s, index=1 if bold else 0)
M = lambda s: ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", s)

def canvas():
    im = Image.new("RGB", (W, H), BG); return im, ImageDraw.Draw(im)

def title(d, t, sub=None):
    d.text((70, 48), t, font=F(46, True), fill=INK)
    if sub: d.text((70, 112), sub, font=F(24), fill=GREY)

def footer(d, n):
    d.text((70, H - 44), "Lifeline  ·  Relate by Neo4j Hackathon", font=F(16), fill=GREY)
    d.text((W - 110, H - 44), f"{n}/9", font=F(16), fill=GREY)

def wrap(d, text, font, width):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if d.textlength(t, font=font) <= width: line = t
        else: out.append(line); line = w
    return out + [line]

def para(d, x, y, text, font, width, fill=INK, gap=10):
    for l in wrap(d, text, font, width):
        d.text((x, y), l, font=font, fill=fill); y += font.size + gap
    return y

def terminal(d, x, y, w, h, lines, size=19, cmd=None):
    d.rounded_rectangle((x, y, x + w, y + h), 16, fill=(29, 29, 31))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse((x + 20 + i * 24, y + 18, x + 34 + i * 24, y + 32), fill=c)
    yy = y + 52
    if cmd:
        d.text((x + 24, yy), "$ " + cmd, font=M(size), fill=(134, 239, 172)); yy += size + 12
    for l in lines:
        col = (235, 235, 240)
        if l.startswith("==") : col = (120, 180, 255)
        if "OK:" in l: col = (134, 239, 172)
        d.text((x + 24, yy), l[:92], font=M(size), fill=col); yy += size + 8

def shot(path, box):
    im = Image.open(path).convert("RGB"); x0, y0, x1, y1 = box
    return im.resize((x1 - x0, y1 - y0), Image.LANCZOS)

scenes = []

def s1():
    im, d = canvas()
    d.text((70, 190), "Lifeline", font=F(120, True), fill=INK)
    para(d, 74, 345, "An offline flood-response graph that lets AI agents answer: which villages are cut off, which route is safe, and why do we believe it.", F(34), 1050, GREY, 12)
    d.rounded_rectangle((74, 560, 560, 616), 28, fill=CARD)
    d.text((98, 572), "Built on Relate by Neo4j  ·  Context, connected", font=F(24), fill=BLUE)
    return im
scenes.append((s1, "When a flood cuts the phone network, field reports arrive as scattered messages. Lifeline turns them into one Relate graph that AI agents can trust and query."))

def s2():
    im, d = canvas(); title(d, "Two ways to get it wrong", "Reports are noisy: rumours, stale updates, duplicates, bad GPS.")
    for i, (h, t, c) in enumerate([("Trust every report", "One rumour closes a road forever. Dry villages are told they are cut off, and routes get 63% longer.", RED),
                                   ("Trust nothing", "A normal map ignores the water. The truck is sent straight through it.", RED),
                                   ("Corroborate", "Weigh each source, let the latest word count once, let an official update overrule. That is a graph question.", GREEN)]):
        x = 70 + i * 395
        d.rounded_rectangle((x, 200, x + 360, 560), 22, fill=CARD)
        d.text((x + 28, 226), h, font=F(30, True), fill=c)
        para(d, x + 28, 290, t, F(25), 305, INK, 10)
    footer(d, 2); return im
scenes.append((s2, "Trust every report, and one rumour closes a road forever. Trust nothing, and the truck drives into the water. The answer is corroboration, and that is a graph problem."))

def s3():
    im, d = canvas(); title(d, "One graph on real roads", "OpenStreetMap, Chengannur and the Pamba basin, Kerala")
    nodes = {"Report": (180, 330, BLUE), "Source": (180, 520, GREY), "Segment": (560, 330, RED), "Junction": (940, 330, INK), "Village": (940, 520, GREEN), "Hospital": (1130, 520, GREEN), "ActiveMission": (560, 520, AMBER)}
    edges = [("Report", "Segment", "ABOUT"), ("Report", "Source", "BY"), ("Segment", "Junction", "FROM / TO"), ("Village", "Junction", "AT"), ("Hospital", "Junction", "AT"), ("ActiveMission", "Village", "TO")]
    for a, b, l in edges:
        xa, ya, _ = nodes[a]; xb, yb, _ = nodes[b]
        d.line((xa, ya, xb, yb), fill=(190, 190, 195), width=4)
        d.text(((xa + xb) / 2 - 30, (ya + yb) / 2 - 24), l, font=F(20, True), fill=GREY)
    for n, (x, y, c) in nodes.items():
        w = d.textlength(n, font=F(26, True)) + 44
        d.rounded_rectangle((x - w / 2, y - 28, x + w / 2, y + 28), 28, fill=c)
        d.text((x - w / 2 + 22, y - 17), n, font=F(26, True), fill=(255, 255, 255))
    for i, (k, v) in enumerate([("20,114", "road segments"), ("109", "villages"), ("166", "hospitals"), ("1,826", "field reports")]):
        x = 70 + i * 300
        d.text((x, 590), k, font=F(44, True), fill=INK); d.text((x, 646), v, font=F(22), fill=GREY)
    footer(d, 3); return im
scenes.append((s3, "The graph holds real roads for the Chengannur and Pamba area in Kerala: twenty thousand road segments, a hundred and nine villages, a hundred and sixty six hospitals, and over eighteen hundred field reports."))

def s4():
    im, d = canvas(); title(d, "Judge tour: one file, no server, no API key")
    lines = [l.rstrip() for l in open(f"{B}/tour.txt").read().splitlines()][:15]
    terminal(d, 70, 130, 1140, 520, lines, 20, "python -m lifeline tour")
    footer(d, 4); return im
scenes.append((s4, "Everything runs from one Relate file, with no server and no API key. The tour shows the belief state, the six villages with no passable route to a hospital, and the best single repair."))

def mapscene(n, name, head, bullets, path):
    def f():
        im, d = canvas(); title(d, head)
        im.paste(shot(path, (0, 0, 800, 500)), (70, 140))
        d.rounded_rectangle((70, 140, 870, 640), 4, outline=(220, 220, 225), width=2)
        y = 150
        for t, c in bullets:
            y = para(d, 905, y, t, F(26, True), 310, c, 8) + 14
        footer(d, n); return im
    return f
scenes.append((mapscene(5, "t", "Ground truth: where the water really is", [("7 villages really cut off", RED), ("940 road segments flooded", INK), ("Simulated on real map geometry", GREY)], "docs/img/map-truth.jpg"), "On the map, the first view is the true flood, simulated on real roads. Seven villages are really cut off."))
scenes.append((mapscene(6, "t", "Trust every report", [("13 villages declared cut off", RED), ("7 of them wrongly", RED), ("1 real cut-off missed", GREY), ("736 dry roads wrongly closed", RED)], "docs/img/map-trust-every-report.jpg"), "Trusting every report closes over seven hundred dry roads, and wrongly cuts off seven villages."))
scenes.append((mapscene(7, "t", "Lifeline: corroborated", [("6 villages declared cut off", INK), ("1 wrongly, 2 real cut-offs missed", INK), ("68 roads wrongly closed", GREEN), ("Rumours shown amber: verify first", AMBER)], "docs/img/map-lifeline.jpg"), "Lifeline's corroboration rule is much closer, with one wrong call and two misses, and marks rumours as verify first instead of closing them."))

def s8():
    im, d = canvas(); title(d, "Held-out results", "15 runs, 1,635 village-runs, 105 truly cut off. Threshold tuned on other seeds.")
    rows = [("Planner", "Unsafe routes", "Wrongly cut off", "Roads wrongly closed", "Route length"),
            ("Static map", "255", "0", "0", "1.00x"), ("Trust every report", "98", "109", "11,257", "1.63x"),
            ("Lifeline", "135", "25", "1,058", "1.05x"), ("Oracle (reported floods)", "82", "0", "0", "1.00x")]
    xs = [70, 460, 680, 900, 1120]
    for r, row in enumerate(rows):
        y = 200 + r * 78
        if r == 3: d.rounded_rectangle((55, y - 14, 1225, y + 58), 14, fill=(232, 243, 255))
        for c, v in enumerate(row):
            col = INK if r else GREY
            if r == 3 and c in (1, 2, 3): col = BLUE
            d.text((xs[c], y), v, font=F(27 if r else 22, bool(r == 3 or r == 0)), fill=col)
    para(d, 70, 610, "Unsafe routes fall 47% versus a normal map. About half of real flooded roads are never reported by anyone, so no method can fix those.", F(24), 1140, GREY, 8)
    footer(d, 8); return im
scenes.append((s8, "On fifteen held-out runs, Lifeline cuts unsafe routes by forty-seven percent against a normal map, and wrongly cuts off four times fewer villages than trusting everything. The limit is honest: about half of real flooded roads are never reported by anyone."))

def s9():
    im, d = canvas(); title(d, "Agents, receipts, and no double dispatch")
    why = [l.rstrip() for l in open(f"{B}/why.txt").read().splitlines()][:9]
    terminal(d, 70, 130, 560, 420, why, 17, "lifeline why 611")
    race = [l.rstrip() for l in open(f"{B}/race.txt").read().splitlines()][:5]
    terminal(d, 660, 130, 550, 250, race, 17, "scripts/dispatch_race.py")
    para(d, 664, 410, "8 agents race for 3 villages over Relate's HTTP API. A uniqueness constraint lets exactly one claim win.", F(24, True), 540, INK, 8)
    para(d, 70, 580, "Agents read and write through Relate's own MCP server, using the skill in skills/lifeline/SKILL.md.", F(24), 1140, GREY, 8)
    footer(d, 9); return im
scenes.append((s9, "Agents query it through Relate's own MCP server, and every answer comes with receipts. Dispatch uses a uniqueness constraint: eight agents raced for three villages, and exactly three won. No village was sent two teams."))

def s10():
    im, d = canvas(); title(d, "How it uses Relate", "One portable .rl file: copy it to a laptop, a phone or a USB stick.")
    feats = ["Geospatial point queries match WhatsApp pins to road segments", "Cypher aggregation computes the corroboration rule", "Transactions commit reports and belief together",
             "Uniqueness constraint stops double dispatch", "Full-text search over raw reports", "MCP server for agents  ·  Python embedded  ·  HTTP API"]
    for i, t in enumerate(feats):
        y = 190 + i * 68
        d.ellipse((74, y + 6, 94, y + 26), fill=BLUE); d.text((116, y), t, font=F(29), fill=INK)
    d.rounded_rectangle((70, 620, 1210, 668), 24, fill=CARD)
    d.text((94, 630), "Simulated flood on real OpenStreetMap roads. Built with Claude Code. Decision support, not an emergency system.", font=F(21), fill=GREY)
    return im
scenes.append((s10, "Lifeline uses Relate's geospatial queries, Cypher aggregation, transactions, constraints, full-text search, and MCP, all in one portable file. The flood and reports are simulated. Built with Claude Code. Code and README are on GitHub."))

PIPER_PY, PIPER_MODEL = os.environ.get("PIPER_PYTHON"), os.environ.get("PIPER_MODEL")

def speak(text, aiff):
    if PIPER_PY and PIPER_MODEL:
        wav = os.path.abspath(aiff.replace(".aiff", ".wav"))
        subprocess.run([PIPER_PY, "-m", "piper", "-m", PIPER_MODEL, "-f", wav, "--length-scale", "0.9", "--sentence-silence", "0.35"],
                       input=text.encode(), check=True, cwd=os.path.dirname(PIPER_MODEL) or ".")
        return wav
    subprocess.run(["say", "-v", "Samantha", "-r", "178", "-o", aiff, text], check=True)
    return aiff

clips = []
total = 0.0
for i, (fn, text) in enumerate(scenes):
    png, aiff, m4a, mp4 = (f"{B}/s{i}.png", f"{B}/s{i}.aiff", f"{B}/s{i}.m4a", f"{B}/s{i}.mp4")
    fn().save(png)
    src = speak(text, aiff)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", "loudnorm=I=-16:TP=-1.5:LRA=7", "-ar", "44100", "-ac", "1", "-c:a", "aac", "-b:a", "128k", m4a], check=True)
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", m4a]).decode()) + 0.7
    total += dur
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", png, "-i", m4a, "-t", f"{dur:.2f}",
                    "-vf", f"fade=t=in:st=0:d=0.25,fade=t=out:st={dur-0.25:.2f}:d=0.25,format=yuv420p", "-af", "apad", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-c:a", "aac", "-b:a", "128k", "-shortest", mp4], check=True)
    clips.append(mp4); print(f"scene {i}: {dur:.1f}s")
with open(f"{B}/list.txt", "w") as f:
    f.write("".join(f"file 's{i}.mp4'\n" for i in range(len(clips))))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{B}/list.txt", "-c", "copy", "docs/lifeline-demo.mp4"], check=True)
print("total", round(total, 1), "s ->", "docs/lifeline-demo.mp4", os.path.getsize("docs/lifeline-demo.mp4") // 1024, "KB")
