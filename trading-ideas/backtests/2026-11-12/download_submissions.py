"""Fetch SEC submissions JSON per CIK (5 concurrent workers, SEC fair-access
<=10 req/s). Filing history: form, filingDate, reportDate."""
import json, os, requests
from concurrent.futures import ThreadPoolExecutor

HDR = {"User-Agent": "MuseResearch research@example.com", "Accept-Encoding": "gzip, deflate"}
cik_map = json.load(open("edgar_cik_map.json"))

def fetch(item):
    t, cik = item
    path = f"edgar_subs/CIK{cik}.json"
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return (t, "have")
    try:
        r = requests.get(f"https://data.sec.gov/submissions/CIK{cik}.json",
                         headers=HDR, timeout=30)
        if r.status_code == 200 and len(r.content) > 1000:
            open(path, "wb").write(r.content)
            return (t, "ok")
        return (t, f"http{r.status_code}")
    except Exception as e:
        return (t, repr(e)[:60])

os.makedirs("edgar_subs", exist_ok=True)
with ThreadPoolExecutor(max_workers=5) as ex:
    results = list(ex.map(fetch, cik_map.items()))
ok = sum(1 for _, s in results if s in ("ok", "have"))
bad = [(t, s) for t, s in results if s not in ("ok", "have")]
print("total:", len(results), "ok/have:", ok, "failed:", len(bad), bad[:10])
