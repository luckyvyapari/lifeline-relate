"""Re-download the OSM extract used by Lifeline (public Overpass mirrors; be polite, one request each)."""
import os, sys, time, urllib.parse, urllib.request

BB = "9.25,76.45,9.45,76.70"
MIRRORS = ["https://maps.mail.ru/osm/tools/overpass/api/interpreter",
           "https://overpass.kumi.systems/api/interpreter",
           "https://overpass-api.de/api/interpreter"]
QUERIES = {
    "roads.json": f'[out:json][timeout:90];(way[highway~"^(trunk|primary|secondary|tertiary|unclassified|residential)$"]({BB}););out geom;',
    "poi.json": f'[out:json][timeout:60];(node[amenity~"^(hospital|clinic|doctors)$"]({BB});node[place~"^(village|town|suburb|hamlet)$"]({BB});way[amenity=hospital]({BB}););out center;',
    "water.json": f'[out:json][timeout:60];(way[waterway~"^(river|canal)$"]({BB});way[bridge=yes][highway~"^(trunk|primary|secondary|tertiary)$"]({BB}););out geom;',
}
os.makedirs("data", exist_ok=True)
for name, q in QUERIES.items():
    for m in MIRRORS:
        try:
            req = urllib.request.Request(m, data=urllib.parse.urlencode({"data": q}).encode(),
                                         headers={"User-Agent": "lifeline-hackathon-research/0.1"})
            body = urllib.request.urlopen(req, timeout=120).read()
            if body.lstrip().startswith(b"{"):
                open(f"data/{name}", "wb").write(body)
                print("ok", name, len(body), "bytes from", m)
                break
        except Exception as e:
            print("fail", m, e, file=sys.stderr)
        time.sleep(3)
    else:
        sys.exit(f"could not fetch {name}")
    time.sleep(3)
