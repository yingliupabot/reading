"""r22-div-init count (PRE_REGISTER §3k):
Count S&P 500 current constituents (sp500_constituents.csv) whose FIRST-EVER
Yahoo dividend date is >= 2006-01-01. Full history (period max) so that a
regular payer since the 1990s is NOT counted as an initiation. <100 events ->
blocked, record backlog (current-constituent universe has survivorship bias,
noted in catalog notes).
"""
import yfinance as yf, pandas as pd, json, sys

cons = pd.read_csv("sp500_constituents.csv")
syms = [str(s).replace(".", "-").replace("/", "-").upper() for s in cons["Symbol"]]
print("constituents:", len(syms))

first_div = {}
CH = 100
for i in range(0, len(syms), CH):
    chunk = syms[i:i + CH]
    try:
        df = yf.download(chunk, start="1980-01-01", end="2026-11-18",
                         actions=True, progress=False, auto_adjust=False)
        if df is None or len(df) == 0:
            print("chunk", i, "empty")
            continue
        if "Dividends" not in df.columns.get_level_values(0):
            print("chunk", i, "no Dividends level")
            continue
        divs = df["Dividends"]
        if isinstance(divs, pd.Series):
            divs = divs.to_frame()
        for t in chunk:
            if t not in divs.columns:
                continue
            s = divs[t]
            s = s[s > 0]
            if len(s):
                first_div[t] = str(s.index.min().date())
    except Exception as e:
        print("chunk", i, "FAIL", type(e).__name__, str(e)[:120])
    print("chunk", i, "done, first_div so far:", len(first_div))

inits = {t: d for t, d in first_div.items() if d >= "2006-01-01"}
print("tickers with any dividend history:", len(first_div))
print("first-ever dividend >= 2006-01-01:", len(inits))
print("initiations (ticker: first div date):")
for t, d in sorted(inits.items(), key=lambda kv: kv[1]):
    print(" ", t, d)
json.dump({"first_div": first_div, "initiations": inits, "n_initiations": len(inits)},
          open("div_init_count.json", "w"), indent=2)
print("VERDICT:", "TESTABLE" if len(inits) >= 100 else "BLOCKED (<100 events)")
