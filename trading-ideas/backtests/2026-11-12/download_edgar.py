"""r16-canslim data probe: fetch SEC company_tickers mapping + companyfacts JSON
for panel tickers (bounded: 516 tickers, SEC fair-access 10 req/s, UA header).
Saves to edgar_facts/ (one JSON per CIK). Logs coverage of key tags."""
import json, os, time, requests, pandas as pd

os.makedirs("edgar_facts", exist_ok=True)
HDR = {"User-Agent": "MuseResearch research@example.com", "Accept-Encoding": "gzip, deflate",
       "Host": "data.sec.gov"}
panel = pd.read_pickle("panel_close.pkl")
tickers = sorted(panel.columns)
print("panel tickers:", len(tickers))

m = requests.get("https://www.sec.gov/files/company_tickers.json", headers={"User-Agent": HDR["User-Agent"]}, timeout=30)
m.raise_for_status()
tmap = {v["ticker"]: str(v["cik_str"]).zfill(10) for v in m.json().values()}
print("sec tickers:", len(tmap))
have = {t: tmap[t] for t in tickers if t in tmap}
missing = [t for t in tickers if t not in tmap]
print("mapped:", len(have), "unmapped:", len(missing), missing[:20])
json.dump(have, open("edgar_cik_map.json", "w"))

done, failed = 0, []
for t, cik in have.items():
    path = f"edgar_facts/CIK{cik}.json"
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        done += 1
        continue
    try:
        r = requests.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json",
                         headers=HDR, timeout=30)
        if r.status_code == 200 and len(r.content) > 1000:
            open(path, "wb").write(r.content)
            done += 1
        else:
            failed.append((t, r.status_code))
    except Exception as e:
        failed.append((t, repr(e)[:80]))
    time.sleep(0.11)  # ~9 req/s, under SEC fair-access guidance
    if done % 50 == 0:
        print("done:", done, flush=True)
print("downloaded:", done, "failed:", len(failed), failed[:10])
