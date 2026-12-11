"""Writes docs/lifeline-demo.srt from the narration text in make_video.py and the real scene lengths in video/build/."""
import ast, re, subprocess

src = ast.parse(open("video/make_video.py").read())
texts = []
for n in ast.walk(src):
    if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "append" and getattr(n.func.value, "id", "") == "scenes":
        t = n.args[0]
        if isinstance(t, ast.Tuple) and isinstance(t.elts[-1], ast.Constant) and isinstance(t.elts[-1].value, str):
            texts.append(t.elts[-1].value)

def dur(i):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"video/build/s{i}.mp4"]).decode())

def ts(x):
    h, r = divmod(x, 3600); m, s = divmod(r, 60)
    return f"{int(h):02}:{int(m):02}:{int(s):02},{int(round((s - int(s)) * 1000)):03}"

out, n, t0 = [], 1, 0.0
for i, text in enumerate(texts):
    d = dur(i); speech = d - 0.7
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    total = sum(len(s) for s in sents); t = t0 + 0.1
    for s in sents:
        seg = speech * len(s) / total
        out.append(f"{n}\n{ts(t)} --> {ts(t + seg - 0.05)}\n{s}\n"); n += 1; t += seg
    t0 += d
open("docs/lifeline-demo.srt", "w").write("\n".join(out))
print(n - 1, "cues, total", round(t0, 1), "s")
