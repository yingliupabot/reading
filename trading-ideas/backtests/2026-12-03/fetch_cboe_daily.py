#!/usr/bin/env python3
"""Fetch one day of CBOE Total/Index/Equity put-call ratios from the redesigned
CBOE daily market-statistics page and append it to the stitched PCR series.

Why this exists (2026-12-03): CBOE redesigned its site ~2026-12-01. The old
`?dt=` bridge and the CDN JSON paths (cdn.cboe.com/api/global/us/options/
market_statistics/daily.json) are dead (302 to a Next.js overview page, S3
AccessDenied). The new daily page
  https://www.cboe.com/markets/us/options/market-statistics/daily?dt=YYYY-MM-DD
serves the table server-side: the HTML (~456KB) embeds the day's ratios and
volumes as JSON (keys are UPPERCASE, e.g. `PUT/CALL RATIO","value":"0.81"`).
No auth, no key, one request per day.

Verified 2026-12-03: values parsed here matched, number for number, an
independent live read of the same page in a browser task AND the
OptionStrategiesInsider page (12-01 Total 0.88 / Index 1.10 / Equity 0.56;
12-02 Total 0.81 / Index 1.00 / Equity 0.55).

Usage:
  python3 fetch_cboe_daily.py 2026-12-02            # print the day's values
  python3 fetch_cboe_daily.py 2026-12-02 series.csv # append if not present
Caveat: CBOE revises the day's splits/OI during the following morning; treat
a same-morning fetch as provisional and re-check settled values before using
a row as backtest input. One request per invocation; do not loop over dates
in a burst (see the daily-digging "摊平" rule).
"""
import json
import re
import sys
import urllib.request

UA = {"User-Agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                     "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")}

RATIO_RE = re.compile(r'([A-Z /+()]*PUT/CALL RATIO)\\",\\"value\\":\\"([\d.]+)\\"')
VOL_RE = re.compile(
    r'SUM OF ALL PRODUCTS\\":\[\{\\"name\\":\\"VOLUME\\",\\"call\\":(\d+),'
    r'\\"put\\":(\d+),\\"total\\":(\d+)')


def fetch_day(day):
    url = ("https://www.cboe.com/markets/us/options/market-statistics/daily"
           f"?dt={day}")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as resp:
        html = resp.read().decode("utf-8", errors="ignore")
    ratios = dict(RATIO_RE.findall(html))
    vol = VOL_RE.search(html)
    out = {"date": day,
           "TOTAL": ratios.get("TOTAL PUT/CALL RATIO"),
           "INDEX": ratios.get("INDEX PUT/CALL RATIO"),
           "EQUITY": ratios.get("EQUITY PUT/CALL RATIO"),
           "VIX": ratios.get("CBOE VOLATILITY INDEX (VIX) PUT/CALL RATIO"),
           "SPX": ratios.get("SPX + SPXW + SPXO PUT/CALL RATIO")}
    if vol:
        out["call"], out["put"], out["total_vol"] = vol.groups()
    return out


if __name__ == "__main__":
    day = sys.argv[1]
    row = fetch_day(day)
    print(json.dumps(row, ensure_ascii=False))
    if len(sys.argv) > 2:
        series = sys.argv[2]
        try:
            existing = open(series, encoding="utf-8").read()
        except FileNotFoundError:
            existing = ""
        if day in existing:
            print(f"{day} already in {series}, not appending")
        else:
            idx = float(row["INDEX"])
            eq = float(row["EQUITY"])
            with open(series, "a", encoding="utf-8") as f:
                f.write(f"{day},{idx:.2f},{eq:.2f},{float(row['TOTAL']):.2f},"
                        f"{idx - eq:.2f}\n")
            print(f"appended {day} to {series}")
