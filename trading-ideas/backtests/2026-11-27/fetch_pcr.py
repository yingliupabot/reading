#!/usr/bin/env python3
"""Checkpointed fetch of CBOE daily PCR ratios via ?dt= (2019-10-07->2026-11-25).

Polite: 1 request per 2 s, UA header, resume from checkpoint CSV, stop after
5 consecutive failures. Only parsed ratios are kept (raw HTML discarded).
Spec: PRE_REGISTER_r23_newwindow.md.
"""
import csv
import json
import os
import re
import subprocess
import sys
import time
from datetime import date, datetime, timezone

ROUND = "_work/2026-11-27-daily-digging"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"
OUT = os.path.join(ROUND, "pcr_2019_2026.csv")
LOG = os.path.join(ROUND, "fetch_pcr.log")

RATIO_RE = re.compile(r'\\"ratios\\":\[(.*?)\]')
PAIR_RE = re.compile(r'\\"name\\":\\"([^\\]+)\\",\\"value\\":\\"([^\\]+)\\"')

def log(msg):
    line = f"{datetime.now(timezone.utc).isoformat()} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")

def trading_days():
    raw = json.load(open(os.path.join(ROUND, "spy_2019.json")))
    res = raw["chart"]["result"][0]
    days = []
    for t, p in zip(res["timestamp"], res["indicators"]["adjclose"][0]["adjclose"]):
        if p is None:
            continue
        d = datetime.fromtimestamp(t, tz=timezone.utc).date()
        if date(2019, 10, 7) <= d <= date(2026, 11, 25):
            days.append(d)
    return sorted(set(days))

def fetch_day(d):
    url = f"https://www.cboe.com/markets/us/options/market-statistics/daily?dt={d.isoformat()}"
    r = subprocess.run(["curl", "-sL", "--max-time", "40", "-A", UA, url],
                       capture_output=True, text=True)
    html = r.stdout or ""
    m = RATIO_RE.search(html)
    row = {"date": d.isoformat(), "TOTAL": "", "EQUITY": "", "INDEX": "",
           "SPX": "", "http_bytes": len(html), "ok": 0}
    if m:
        dd = dict(PAIR_RE.findall(m.group(1)))
        row["TOTAL"] = dd.get("TOTAL PUT/CALL RATIO", "")
        row["EQUITY"] = dd.get("EQUITY PUT/CALL RATIO", "")
        row["INDEX"] = dd.get("INDEX PUT/CALL RATIO", "")
        row["SPX"] = dd.get("SPX + SPXW + SPXO PUT/CALL RATIO",
                            dd.get("SPX + SPXW PUT/CALL RATIO", ""))
        row["ok"] = 1 if row["TOTAL"] else 0
    return row

def main():
    days = trading_days()
    log(f"trading days in window: {len(days)} ({days[0]} -> {days[-1]})")
    done = set()
    if os.path.exists(OUT):
        with open(OUT) as f:
            for r in csv.DictReader(f):
                done.add(r["date"])
        log(f"resuming: {len(done)} dates already in checkpoint")
    mode = "a" if os.path.exists(OUT) else "w"
    n_new = n_ok = n_fail = consec = 0
    with open(OUT, mode, newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date", "TOTAL", "EQUITY", "INDEX",
                                          "SPX", "http_bytes", "ok"])
        if mode == "w":
            w.writeheader()
        for d in days:
            if d.isoformat() in done:
                continue
            row = fetch_day(d)
            w.writerow(row)
            f.flush()
            n_new += 1
            if row["ok"]:
                n_ok += 1
                consec = 0
            else:
                n_fail += 1
                consec += 1
                log(f"FAIL {d.isoformat()} bytes={row['http_bytes']} consec={consec}")
                if consec >= 5:
                    log("STOP: 5 consecutive failures")
                    break
            if n_new % 100 == 0:
                log(f"progress: {n_new} fetched this run, {n_ok} ok, {n_fail} no-ratio")
            time.sleep(2.0)
    log(f"DONE this run: fetched={n_new} ok={n_ok} no-ratio={n_fail}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
