"""r23-ict-fvg-anytouch: RESCUE of r23-ict-fvg (RUN_LOG pre-registration).
Diagnosis: the CE (50% line) entry filter delays entry until the retracement
is already deep, so entries chase exhausted moves (153 trades, full Sharpe
-0.231). Fix: enter on ANY close inside the gap (drop the CE requirement);
formation, quality filter, stop, target, 10-day forced exit unchanged.
- Bullish FVG on day i: low[i] > high[i-2]; gap [high[i-2], low[i]], CE = mid.
  Bearish: high[i] < low[i-2]; gap [high[i], low[i-2]], CE = mid.
- Quality filter: middle bar body |close-open| >= 1.5x mean body of prior 20
  days; and close[i] above 50-day SMA (bullish) / below (bearish).
- Entry: a later day's close enters the gap and reaches CE (bull: close <= CE
  while inside the gap; bear: close >= CE while inside) -> enter next day open.
  If a close crosses the far end (bull: close < high[i-2]; bear: close >
  low[i-2]) the FVG is void. One entry per FVG; one position at a time;
  pending FVGs keep being checked for invalidation while holding, entry
  checks resume when flat.
- Stop: bull = high[i-2] x 0.999; bear = low[i-2] x 1.001. Target: highest
  high / lowest low of the 10 bars before formation (i-10..i-1). Forced exit
  at close of the 10th trading day after entry.
- Cost 5bps entry + 5bps exit. Price-path returns as in turtle-soup.
Window daily 2006-01-03->2026-11-18. legs = actual trades. Native daily.
Note (per PRE_REGISTER): killing the daily version does not kill the
intraday version, which needs minute bars (data gate)."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report
from r23_common import spy_ohlc_adj, load_adj

df = spy_ohlc_adj().loc["2006-01-03":"2026-11-18"]
O, H, L, C = df["open"].values, df["high"].values, df["low"].values, df["close"].values
idx = df.index
n = len(df)
COST = 0.0005
body = np.abs(C - O)
sma50 = pd.Series(C).rolling(50).mean().values

strat = pd.Series(0.0, index=idx)
trades = 0
formed = {"bull": 0, "bear": 0}
entered = 0
voided = 0
pending_fvgs = []  # dicts: dir, lo, hi, ce, stop, target, form_idx
pos = None
pending_entry = None  # (dir, stop, target)

for i in range(50, n):
    # --- formation scan (every day, even while holding) ---
    if i >= 2:
        avg_body = body[i - 20:i].mean()
        if L[i] > H[i - 2] and body[i - 1] >= 1.5 * avg_body and C[i] > sma50[i]:
            lo, hi = H[i - 2], L[i]
            pending_fvgs.append({"dir": 1, "lo": lo, "hi": hi, "ce": (lo + hi) / 2,
                                 "stop": lo * 0.999,
                                 "target": H[i - 10:i].max(), "form_idx": i})
            formed["bull"] += 1
        elif H[i] < L[i - 2] and body[i - 1] >= 1.5 * avg_body and C[i] < sma50[i]:
            lo, hi = H[i], L[i - 2]
            pending_fvgs.append({"dir": -1, "lo": lo, "hi": hi, "ce": (lo + hi) / 2,
                                 "stop": hi * 1.001,
                                 "target": L[i - 10:i].min(), "form_idx": i})
            formed["bear"] += 1
    # --- entry fill (from a signal yesterday) ---
    if pending_entry is not None:
        d, stop, target = pending_entry
        pos = {"dir": d, "entry": O[i], "entry_idx": i, "stop": stop, "target": target}
        exited = False
        if d == 1:
            if L[i] <= stop:
                strat.iloc[i] = stop / O[i] - 1 - 2 * COST
                exited = True
            elif H[i] >= target:
                strat.iloc[i] = target / O[i] - 1 - 2 * COST
                exited = True
            else:
                strat.iloc[i] = C[i] / O[i] - 1 - COST
        else:
            if H[i] >= stop:
                strat.iloc[i] = O[i] / stop - 1 - 2 * COST
                exited = True
            elif L[i] <= target:
                strat.iloc[i] = O[i] / target - 1 - 2 * COST
                exited = True
            else:
                strat.iloc[i] = O[i] / C[i] - 1 - COST
        pending_entry = None
        trades += 1
        entered += 1
        if exited:
            pos = None
        continue
    # --- holding exits ---
    if pos is not None:
        d = pos["dir"]
        exited = False
        if d == 1:
            if L[i] <= pos["stop"]:
                strat.iloc[i] = pos["stop"] / C[i - 1] - 1 - COST
                exited = True
            elif H[i] >= pos["target"]:
                strat.iloc[i] = pos["target"] / C[i - 1] - 1 - COST
                exited = True
            elif i >= pos["entry_idx"] + 10:
                strat.iloc[i] = C[i] / C[i - 1] - 1 - COST
                exited = True
            else:
                strat.iloc[i] = C[i] / C[i - 1] - 1
        else:
            if H[i] >= pos["stop"]:
                strat.iloc[i] = C[i - 1] / pos["stop"] - 1 - COST
                exited = True
            elif L[i] <= pos["target"]:
                strat.iloc[i] = C[i - 1] / pos["target"] - 1 - COST
                exited = True
            elif i >= pos["entry_idx"] + 10:
                strat.iloc[i] = C[i - 1] / C[i] - 1 - COST
                exited = True
            else:
                strat.iloc[i] = C[i - 1] / C[i] - 1
        if exited:
            pos = None
        # still check pending FVG invalidation while holding
        keep = []
        for f in pending_fvgs:
            if f["dir"] == 1 and C[i] < f["lo"]:
                voided += 1
            elif f["dir"] == -1 and C[i] > f["hi"]:
                voided += 1
            else:
                keep.append(f)
        pending_fvgs = keep
        continue
    # --- flat: check pending FVGs for entry triggers / invalidation ---
    keep = []
    triggered = None
    for f in pending_fvgs:
        if f["dir"] == 1:
            if C[i] < f["lo"]:
                voided += 1
                continue
            if f["lo"] <= C[i] <= f["hi"]:
                triggered = f
                continue  # consumed by entry
            keep.append(f)
        else:
            if C[i] > f["hi"]:
                voided += 1
                continue
            if f["lo"] <= C[i] <= f["hi"]:
                triggered = f
                continue
            keep.append(f)
    pending_fvgs = keep
    if triggered is not None:
        pending_entry = (triggered["dir"], triggered["stop"], triggered["target"])
print("FVGs formed:", formed, "entered:", entered, "voided:", voided,
      "still pending:", len(pending_fvgs), "trades:", trades,
      "open pos at end:", pos is not None)
spy = load_adj("SPY")
out = report("r23-ict-fvg-anytouch", strat, strat, 252, spy,
             spy.pct_change().loc[strat.index], trades, "2006-01->2026-11")
out["fvgs_formed"] = formed
out["fvgs_entered"] = entered
out["fvgs_voided"] = voided
out["screen_dates"] = [str(strat.index[0].date()), str(strat.index[int(len(strat)*0.8)-1].date())]
out["holdout_dates"] = [str(strat.index[int(len(strat)*0.8)].date()), str(strat.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r23-ict-fvg-anytouch.json", "w"), indent=2, ensure_ascii=False)
