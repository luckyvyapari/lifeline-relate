"""Print the README tables from results/eval.json."""
import json, sys
res = json.load(open("results/eval.json"))
names = ["static map (no reports)", "trust every report", "Lifeline (corroborated)", "Lifeline + graph propagation", "oracle (knows every reported flood)"]


def agg(th):
    tot = {n: dict(unsafe=0, fc=0, mc=0, wc=0, det=[]) for n in names}
    for r in res:
        for n in names:
            p = r["by_threshold"][th][n]
            t = tot[n]
            t["unsafe"] += p["unsafe_routes"]; t["fc"] += p["false_cutoffs"]; t["mc"] += p["missed_cutoffs"]
            t["wc"] += p["wrongly_closed"]
            if p["detour"]:
                t["det"].append(p["detour"])
    return tot


vill = sum(r["villages"] for r in res)
cut = sum(r["truly_cut_off"] for r in res)
print(f"runs={len(res)} village-runs={vill} truly cut off={cut}\n")
print("| Planner | Unsafe routes | Wrongly declared cut off | Cut-offs missed | Roads wrongly closed | Mean detour |")
print("|---|---|---|---|---|---|")
for n, t in agg("0.8").items():
    print(f"| {n} | {t['unsafe']} | {t['fc']} | {t['mc']} | {t['wc']} | {sum(t['det'])/len(t['det']):.2f}x |")
print("\nThreshold sweep (Lifeline):")
print("| Closing threshold | Unsafe routes | Wrongly cut off | Roads wrongly closed | Mean detour |")
print("|---|---|---|---|---|")
for th in sorted({k for r in res for k in r["by_threshold"]}, key=float):
    t = agg(th)["Lifeline (corroborated)"]
    print(f"| {th} | {t['unsafe']} | {t['fc']} | {t['wc']} | {sum(t['det'])/len(t['det']):.2f}x |")
st = sum(r["intake"]["linked_to_exact_segment"] for r in res); tr = sum(r["intake"]["reports"] for r in res)
print(f"\nintake: {st}/{tr} reports linked to the exact segment ({100*st/tr:.0f}%)")
for noise in (0.3, 0.5, 0.7):
    rs = [r for r in res if r["noise"] == noise]
    s = sum(r["by_threshold"]["0.8"]["static map (no reports)"]["unsafe_routes"] for r in rs)
    t = sum(r["by_threshold"]["0.8"]["trust every report"]["unsafe_routes"] for r in rs)
    l = sum(r["by_threshold"]["0.8"]["Lifeline (corroborated)"]["unsafe_routes"] for r in rs)
    tf = sum(r["by_threshold"]["0.8"]["trust every report"]["false_cutoffs"] for r in rs)
    lf = sum(r["by_threshold"]["0.8"]["Lifeline (corroborated)"]["false_cutoffs"] for r in rs)
    print(f"noise {noise}: unsafe static/trust/lifeline = {s}/{t}/{l}; false cut-offs trust/lifeline = {tf}/{lf}")
