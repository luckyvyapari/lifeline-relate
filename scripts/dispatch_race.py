"""8 dispatcher agents race to claim 3 villages over Relate's HTTP API. Exactly 3 claims may win."""
import base64, json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.request, urllib.error

PORT = 7484
tmp = tempfile.mkdtemp()
store = os.path.join(tmp, "race.rl")
shutil.copy("stores/demo.rl", store)
relate = shutil.which("relate") or os.path.expanduser("~/.local/bin/relate")
srv = subprocess.Popen([relate, "serve", "-d", store, "--http", str(PORT)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

def wait_ready(timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        if os.path.exists(store + ".auth-token"):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{PORT}/", timeout=1)
                return
            except urllib.error.HTTPError:
                return          # server answered (auth required): it is up
            except Exception:
                pass
        time.sleep(0.2)
    srv.terminate()
    sys.exit("relate serve did not start in time")


wait_ready()
auth = open(store + ".auth-token").read().strip()
hdr = {"Content-Type": "application/json", "Authorization": "Basic " + base64.b64encode(auth.encode()).decode()}


def q(stmt, params=None):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/db/neo4j/query/v2", method="POST", headers=hdr,
                                 data=json.dumps({"statement": stmt, "parameters": params or {}}).encode())
    try:
        return json.load(urllib.request.urlopen(req))
    except urllib.error.HTTPError as e:
        return json.load(e)


villages = ["Karippuzha", "Kidangara", "Kunnamkari"]
wins, losses, lock = [], [], threading.Lock()


def agent(i):
    for v in villages:
        r = q("MATCH (v:Village {name: $v}) CREATE (m:ActiveMission {village: $v, agent: $a}) CREATE (m)-[:TO]->(v)",
              {"v": v, "a": f"agent-{i}"})
        with lock:
            (losses if r.get("errors") else wins).append((f"agent-{i}", v))


try:
    ts = [threading.Thread(target=agent, args=(i,)) for i in range(8)]
    [t.start() for t in ts]; [t.join() for t in ts]
    rows = q("MATCH (m:ActiveMission) RETURN m.village AS v, m.agent AS a ORDER BY v")["data"]["values"]
finally:
    srv.terminate()
    srv.wait(timeout=10)
print(f"claims attempted: {len(wins) + len(losses)}   won: {len(wins)}   rejected by constraint: {len(losses)}")
for v, a in rows:
    print(f"  {v}: {a}")
assert len(wins) == 3 and len(rows) == 3, "double dispatch!"
print("OK: no village was dispatched twice")
shutil.rmtree(tmp, ignore_errors=True)
