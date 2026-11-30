"""Second pass (threaded): download older submissions index files listed in each
CIK's main submissions JSON (filings.files), for pre-'recent'-window coverage."""
import json, os, requests, glob
from concurrent.futures import ThreadPoolExecutor

HDR = {"User-Agent": "MuseResearch research@example.com", "Accept-Encoding": "gzip, deflate"}

def fetch(name):
    out = f"edgar_subs/{name}"
    if os.path.exists(out) and os.path.getsize(out) > 1000:
        return (name, "have")
    try:
        r = requests.get(f"https://data.sec.gov/submissions/{name}", headers=HDR, timeout=30)
        if r.status_code == 200 and len(r.content) > 1000:
            open(out, "wb").write(r.content)
            return (name, "ok")
        return (name, f"http{r.status_code}")
    except Exception as e:
        return (name, repr(e)[:60])

names = set()
for path in sorted(glob.glob("edgar_subs/CIK*.json")):
    if "-submissions-" in path:
        continue
    try:
        d = json.load(open(path))
    except Exception:
        continue
    for f in d.get("filings", {}).get("files", []):
        names.add(f["name"])
print("older files to fetch:", len(names))
with ThreadPoolExecutor(max_workers=5) as ex:
    results = list(ex.map(fetch, sorted(names)))
ok = sum(1 for _, s in results if s in ("ok", "have"))
bad = [(t, s) for t, s in results if s not in ("ok", "have")]
print("ok/have:", ok, "failed:", len(bad), bad[:10])
