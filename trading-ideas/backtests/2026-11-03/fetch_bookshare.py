"""Fetch EDGAR companyfacts for tradable insider CIKs, extract per-accession
book/share (equity + shares outstanding, same filing), PIT-ready.
Polite: 8 workers, ~5 req/s effective, UA header, retries on 429/5xx.
Output: bookshare.csv (cik, accn, filed, end, form, equity, shares, book_per_share)
"""
import requests, time, json, sys, os
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Semaphore

BASE = os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-03-daily-digging")
trad = pd.read_csv(BASE + "/insider_tradable_h84.csv", dtype={"issuer_cik": str})
ciks = sorted(set(str(x).zfill(10) for x in trad.issuer_cik))
print("CIKs to fetch:", len(ciks), flush=True)
HDR = {"User-Agent": "Muse research contact@example.com", "Accept-Encoding": "gzip"}
EQ_KEYS = ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]
SH_KEYS = ["EntityCommonStockSharesOutstanding", "CommonStockSharesOutstanding"]
rate = Semaphore(8)

def fetch(cik):
    for attempt in range(3):
        try:
            with rate:
                r = requests.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json",
                                 headers=HDR, timeout=60)
            if r.status_code == 404:
                return cik, None, "404"
            if r.status_code in (429, 500, 502, 503):
                time.sleep(2 * (attempt + 1)); continue
            if r.status_code != 200:
                return cik, None, f"http{r.status_code}"
            j = r.json()
            facts = j.get("facts", {}).get("us-gaap", {})
            out = {}
            for key in EQ_KEYS:
                if key in facts:
                    out["eq"] = facts[key]["units"]
                    break
            for key in SH_KEYS:
                if key in facts:
                    out["sh"] = facts[key]["units"]
                    break
            if "eq" not in out or "sh" not in out:
                return cik, None, "missing-concept"
            # join by accession: per accn, latest-end equity and shares
            eq_by_accn, sh_by_accn = {}, {}
            for unit, vals in out["eq"].items():
                for v in vals:
                    accn = v.get("accn")
                    if not accn: continue
                    cur = eq_by_accn.get(accn)
                    if cur is None or str(v.get("end")) > str(cur.get("end")):
                        eq_by_accn[accn] = v
            for unit, vals in out["sh"].items():
                for v in vals:
                    accn = v.get("accn")
                    if not accn: continue
                    cur = sh_by_accn.get(accn)
                    if cur is None or str(v.get("end")) > str(cur.get("end")):
                        sh_by_accn[accn] = v
            rows = []
            for accn, ev in eq_by_accn.items():
                sv = sh_by_accn.get(accn)
                if sv is None: continue
                try:
                    eq, sh = float(ev["val"]), float(sv["val"])
                except (KeyError, TypeError, ValueError):
                    continue
                if eq <= 0 or sh <= 0: continue
                rows.append({"cik": cik, "accn": accn, "filed": ev.get("filed"),
                             "end": ev.get("end"), "form": ev.get("form"),
                             "equity": eq, "shares": sh, "book_per_share": eq / sh})
            return cik, rows, "ok"
        except Exception as e:
            time.sleep(1)
            if attempt == 2:
                return cik, None, f"err:{str(e)[:60]}"
    return cik, None, "retry-exhausted"

all_rows, fails = [], []
t0 = time.time()
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(fetch, c): c for c in ciks}
    done = 0
    for fut in as_completed(futs):
        cik, rows, status = fut.result()
        done += 1
        if rows:
            all_rows.extend(rows)
        else:
            fails.append((cik, status))
        if done % 500 == 0:
            print(f"{done}/{len(ciks)}  elapsed {time.time()-t0:.0f}s  rows {len(all_rows)} fails {len(fails)}", flush=True)
df = pd.DataFrame(all_rows)
df.to_csv(BASE + "/insider_bookshare.csv", index=False)
pd.DataFrame(fails, columns=["cik", "status"]).to_csv(BASE + "/insider_bookshare_fails.csv", index=False)
print(f"DONE {done} CIKs in {time.time()-t0:.0f}s, book/share rows {len(df)}, CIKs with rows {df.cik.nunique() if len(df) else 0}, fails {len(fails)}")
print(pd.DataFrame(fails, columns=["cik", "status"])["status"].value_counts().to_dict() if fails else "no fails")
