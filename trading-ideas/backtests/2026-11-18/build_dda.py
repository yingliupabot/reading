"""Add a `dda` (Depreciation & Amortization) column to annual_r19.pkl ->
annual_r21.pkl, for r21-oshaughnessy-trending-value (EBITDA = ebit + dda).
Same pick rule as parse_edgar_r19.py: flow tag, 10-K CY#### frames, first tag
with >=8 annual values wins (tag order below). Filed/end columns untouched.
"""
import json, re, pickle
import pandas as pd

ARE = re.compile(r"^CY(\d{4})$")
TAGS = ["DepreciationDepletionAndAmortization",
        "DepreciationAmortizationAndAccretionNet",
        "Depreciation"]


def load_availability(cik):
    import glob
    out = {}
    paths = [f"edgar_subs/CIK{cik}.json"] + sorted(glob.glob(f"edgar_subs/CIK{cik}-submissions-*.json"))
    for path in paths:
        try:
            d = json.load(open(path))
        except Exception:
            continue
        rec = d.get("filings", {}).get("recent", {})
        for form, fd, rd in zip(rec.get("form", []), rec.get("filingDate", []),
                                rec.get("reportDate", [])):
            if form in ("10-Q", "10-K", "10-Q/A", "10-K/A") and rd:
                key = (form if form in ("10-Q", "10-K") else form[:4], rd)
                if key not in out or fd < out[key]:
                    out[key] = fd
    return out


def availability(avail, end, fallback_days=60):
    for f in ("10-Q", "10-K"):
        if (f, end) in avail:
            return avail[(f, end)]
    try:
        return (pd.Timestamp(end) + pd.Timedelta(days=fallback_days)).strftime("%Y-%m-%d")
    except Exception:
        return None


def annual_flow(units, avail):
    out = {}
    for unit, arr in units.items():
        for e in arr:
            if not e.get("frame") or e.get("form") != "10-K":
                continue
            m = ARE.match(e["frame"])
            if not m:
                continue
            y = int(m.group(1))
            if y not in out:
                av = availability(avail, e.get("end", ""), 60)
                out[y] = (float(e["val"]), av, e.get("end", ""))
    return out


ANNUAL = pickle.load(open("annual_r19.pkl", "rb"))
cik_map = json.load(open("edgar_cik_map.json"))
n_ok = 0
for t, df in ANNUAL.items():
    cik = cik_map.get(t)
    if not cik:
        df["dda"] = pd.NA
        continue
    try:
        d = json.load(open(f"edgar_facts/CIK{cik}.json"))
    except Exception:
        df["dda"] = pd.NA
        continue
    g = d.get("facts", {}).get("us-gaap", {})
    avail = load_availability(cik)
    series = None
    for tag in TAGS:
        if tag not in g:
            continue
        s = annual_flow(g[tag].get("units", {}), avail)
        if len(s) >= 8:
            series = s
            break
    if series:
        df["dda"] = [series[y][0] if y in series else pd.NA for y in df.index]
        n_ok += 1
    else:
        df["dda"] = pd.NA
print("tickers with dda column populated:", n_ok, "of", len(ANNUAL))
with open("annual_r21.pkl", "wb") as f:
    pickle.dump(ANNUAL, f)
print("saved annual_r21.pkl")
