"""Check D&A coverage in raw EDGAR facts for the S&P 500 panel (for §3j)."""
import json, re, pickle, sys
import pandas as pd
ARE = re.compile(r"^CY(\d{4})$")
panel = pd.read_pickle("panel_close.pkl")
cik_map = json.load(open("edgar_cik_map.json"))
TAGS = ["DepreciationDepletionAndAmortization",
        "DepreciationAmortizationAndAccretionNet",
        "Depreciation"]
counts = {"any": 0}
per_ticker = {}
for t in sorted(panel.columns):
    cik = cik_map.get(t)
    if not cik:
        continue
    try:
        d = json.load(open(f"edgar_facts/CIK{cik}.json"))
    except Exception:
        continue
    g = d.get("facts", {}).get("us-gaap", {})
    years = set()
    used = None
    for tag in TAGS:
        if tag not in g:
            continue
        ys = set()
        for unit, arr in g[tag].get("units", {}).items():
            for e in arr:
                if e.get("frame") and e.get("form") == "10-K" and ARE.match(e["frame"]):
                    ys.add(int(ARE.match(e["frame"]).group(1)))
        if len(ys) >= 8:
            years = ys
            used = tag
            break
    if years:
        counts["any"] += 1
        per_ticker[t] = (used, min(years), max(years), len(years))
print("tickers with >=8 annual D&A values:", counts["any"], "of", len(panel.columns))
import collections
print(collections.Counter(v[0] for v in per_ticker.values()))
print("sample:", list(per_ticker.items())[:5])
json.dump({k: list(v) for k, v in per_ticker.items()}, open("dda_coverage.json", "w"))
