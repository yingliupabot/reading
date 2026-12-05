"""r76 SmileSlope — independent backtest (main flow, fresh code).

Reads OSAP PredictorLSretWide.parquet directly + SPY monthly returns fetched
independently from Yahoo chart API (urllib, no shared code with hunter scripts).
Applies PRE_REGISTER_r76.md exactly: window 2006-01->2023-01, split 2019-08/2019-09,
cost 10bp/month, gates max(0.6, SPY+0.5) per segment, bear segment = months with
SPY monthly-close drawdown >= 20% (merged). Sharpe rf=0, monthly sqrt(12).
Bear-segment Sharpe is monthly-basis here (only monthly strategy returns exist;
no daily series) — disclosed in notes, not directly comparable to daily-basis
bear Sharpes of daily strategies.
"""
import json, math, os, datetime, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
import pandas as pd

# --- 1. OSAP SmileSlope monthly returns (percent/month, pre-cost) ---
PQ = os.path.join(BASE, "_work", "PredictorLSretWide.parquet")  # data, not in repo; fetch with download_osap.py
df = pd.read_parquet(PQ, columns=["date", "SmileSlope"])
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values("date").reset_index(drop=True)
valid = df.dropna(subset=["SmileSlope"]).copy()
print("SmileSlope rows total:", len(df), "non-null:", len(valid))
print("first valid:", valid["date"].iloc[0].date(), "last valid:", valid["date"].iloc[-1].date())
print("nulls after last valid:", int(df["date"].gt(valid["date"].iloc[-1]).sum()),
      "nulls before first valid:", int(df["date"].lt(valid["date"].iloc[0]).sum()))
# window check
w = valid[(valid["date"] >= "2006-01-01") & (valid["date"] <= "2023-01-31")].copy()
print("window 2006-01..2023-01 months:", len(w), "first:", w["date"].iloc[0].date(), "last:", w["date"].iloc[-1].date())
assert len(w) == 205, len(w)
w["ym"] = w["date"].dt.strftime("%Y-%m")

# --- 2. SPY monthly returns from Yahoo chart API (adj close, monthly last close) ---
P1 = 1104537600  # 2005-01-01 (need Dec-2005 close for Jan-2006 return)
P2 = int(datetime.datetime(2026, 12, 4, 23, 59, 59, tzinfo=datetime.timezone.utc).timestamp())
url = (f"https://query1.finance.yahoo.com/v8/finance/chart/SPY"
       f"?period1={P1}&period2={P2}&interval=1d&events=div%7Csplit")
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"})
with urllib.request.urlopen(req, timeout=60) as resp:
    res = json.load(resp)["chart"]["result"][0]
ts = res["timestamp"]
adj = res["indicators"]["adjclose"][0]["adjclose"]
daily = [(datetime.datetime.fromtimestamp(x, datetime.timezone.utc).date(), a)
         for x, a in zip(ts, adj) if a is not None]
print("SPY daily rows:", len(daily), "first:", daily[0], "last:", daily[-1])
# monthly last close
mclose = {}
for d, a in daily:
    mclose[(d.year, d.month)] = a
months = sorted(mclose)
spy_mo = []
for i in range(1, len(months)):
    y, m = months[i]
    py, pm = months[i - 1]
    r = mclose[(y, m)] / mclose[(py, pm)] - 1.0
    spy_mo.append({"ym": f"{y:04d}-{m:02d}", "spy_ret": r})
spy = pd.DataFrame(spy_mo)
print("SPY monthly rows:", len(spy), "first:", spy.iloc[0]["ym"], "last:", spy.iloc[-1]["ym"])
spy.to_csv(os.path.join(BASE, "spy_mo_r76.csv"), index=False)

# --- 3. Merge on month ---
m = w.merge(spy, on="ym", how="inner")
print("merged months:", len(m))
assert len(m) == 205
m["strat_pre"] = m["SmileSlope"] / 100.0          # OSAP is in percent
m["strat_post"] = m["strat_pre"] - 0.0010          # 10bp/month cost
m["strat_post20"] = m["strat_pre"] - 0.0020        # sensitivity: 20bp/month

# --- 4. Bear months: SPY monthly-close drawdown >= 20% ---
closes = pd.Series({(y, mo): mclose[(y, mo)] for (y, mo) in months})
peak = closes.cummax()
dd = closes / peak - 1.0
bear_yms = {f"{y:04d}-{mo:02d}" for (y, mo), v in dd.items() if v <= -0.20}
m["bear"] = m["ym"].isin(bear_yms)
print("bear months in window:", int(m["bear"].sum()), sorted(m.loc[m["bear"], "ym"].tolist()))

def sharpe(s):
    s = pd.Series(s, dtype=float)
    if len(s) < 2 or s.std(ddof=1) == 0:
        return float("nan")
    return float(s.mean() / s.std(ddof=1) * math.sqrt(12))

def cumret(s):
    return float((1 + pd.Series(s, dtype=float)).prod() - 1)

def maxdd(s):
    c = (1 + pd.Series(s, dtype=float)).cumprod()
    return float((c / c.cummax() - 1).min())

SPLIT = "2019-08"
scr = m[m["ym"] <= SPLIT]
hol = m[m["ym"] > SPLIT]
print("screen months:", len(scr), "holdout months:", len(hol))

out = {"window": "2006-01..2023-01", "split": SPLIT, "cost_bpm": 10,
       "n_months": len(m), "n_bear_months": int(m["bear"].sum())}
for label, sub in [("full", m), ("screen", scr), ("holdout", hol)]:
    out[label] = {
        "n": len(sub),
        "strat_sharpe_pre": sharpe(sub["strat_pre"]),
        "strat_sharpe_post": sharpe(sub["strat_post"]),
        "strat_sharpe_post20": sharpe(sub["strat_post20"]),
        "spy_sharpe": sharpe(sub["spy_ret"]),
        "gate": max(0.6, sharpe(sub["spy_ret"]) + 0.5),
        "strat_mean_mo_post": float(sub["strat_post"].mean()),
        "strat_cum_post": cumret(sub["strat_post"]),
        "spy_cum": cumret(sub["spy_ret"]),
        "strat_maxdd_post": maxdd(sub["strat_post"]),
        "spy_maxdd": maxdd(sub["spy_ret"]),
    }
bear = m[m["bear"]]
out["bear"] = {
    "n": len(bear),
    "strat_sharpe_post": sharpe(bear["strat_post"]),
    "spy_sharpe": sharpe(bear["spy_ret"]),
    "strat_cum_post": cumret(bear["strat_post"]),
    "spy_cum": cumret(bear["spy_ret"]),
}
for k in ["full", "screen", "holdout"]:
    s, g = out[k]["strat_sharpe_post"], out[k]["gate"]
    out[k]["pass_post"] = bool(s >= g)
out["bear"]["pass_post"] = bool(out["bear"]["strat_sharpe_post"] >= out["bear"]["spy_sharpe"])
out["verdict"] = "COMPLIANT" if (out["screen"]["pass_post"] and out["holdout"]["pass_post"]
                                 and out["bear"]["pass_post"]) else "KILLED"

print(json.dumps(out, indent=2))
with open(os.path.join(BASE, "results_r76.json"), "w") as f:
    json.dump(out, f, indent=2)
print("VERDICT:", out["verdict"])
