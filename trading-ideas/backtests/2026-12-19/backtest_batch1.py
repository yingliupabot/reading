"""Batch1 backlog unlock: r424 Virag MBB models 4/2/3, r635 SetupAlpha rotation.
See PRE_REGISTER_batch1.md (frozen 2026-12-19 before running)."""
import numpy as np, pandas as pd
import common_bt as cb
from bt_helpers import month_ends, finish_monthly

# ---------- r424 Virag ----------
UNI = ["SPY", "EFA", "IEF", "TIP", "EEM", "IWM", "XLB", "IYR", "TLT"]
panel = cb.load_panel(UNI, start="2005-06-01", end="2026-12-19")
me = month_ends(panel[UNI])
mret = me.pct_change()

def virag_weights(model):
    rows = {}; prev = None
    for d in me.index:
        r = mret.loc[d]
        if r.isna().any() or d < pd.Timestamp("2006-01-01"):
            continue
        if model == 2:  # winners only, no cash
            s = r.clip(lower=0)
            if s.sum() <= 0:
                w = prev.copy() if prev is not None else pd.Series(1/9, index=UNI)
            else:
                w = s / s.sum()
            w = w.reindex(UNI).fillna(0); w["CASH"] = 0.0
        else:  # drop k weakest incl cash(0)
            k = 1 if model == 3 else 2
            vals = np.sort(np.append(r.values, 0.0))
            base = vals[k-1]  # k-th weakest return is the baseline
            s = (r - base).clip(lower=0)
            cash_s = max(0.0, 0.0 - base)
            tot = s.sum() + cash_s
            w = s / tot; w["CASH"] = cash_s / tot
        rows[d] = w; prev = w.drop(labels=["CASH"], errors="ignore")
    W = pd.DataFrame(rows).T.fillna(0)
    return W[UNI + ["CASH"]]

for rid, model in (("r424", 4), ("r424b", 2), ("r424c", 3)):
    W = virag_weights(model)
    print(rid, "model", model, W.shape, W.index[0].date(), W.index[-1].date(),
          "avg cash %.3f" % W["CASH"].mean())
    p = panel.copy(); p["CASH"] = 1.0
    finish_monthly(rid, p, W, {"id": rid, "model": model, "universe": UNI,
                               "source": "Virag 2014 NAAIM Wagner"})

# ---------- r635 SetupAlpha ----------
UNI2 = ["SPY", "GLD", "TLT", "SHY"]
panel2 = cb.load_panel(UNI2, start="2005-01-01", end="2026-12-19")
me2 = month_ends(panel2[UNI2])
rows = {}
for d in me2.index:
    if d < pd.Timestamp("2006-01-01"):
        continue
    hist = panel2.loc[:d]
    if len(hist) < 253:
        continue
    scores = {}
    for t in ("SPY", "GLD", "TLT"):
        c = hist[t].dropna()
        if len(c) < 253:
            scores = None; break
        scores[t] = np.mean([c.iloc[-1] / c.iloc[-1 - k] - 1 for k in (63, 126, 252)])
    if scores is None:
        continue
    best = max(scores, key=scores.get)
    w = pd.Series(0.0, index=UNI2)
    w[best if scores[best] > 0 else "SHY"] = 1.0
    rows[d] = w
W2 = pd.DataFrame(rows).T
print("r635 weights", W2.shape, W2.index[0].date(), W2.index[-1].date(),
      "hold mix", W2.mean().round(3).to_dict())
finish_monthly("r635", panel2, W2, {"id": "r635", "universe": UNI2,
                                    "source": "SetupAlpha RealTest code"})
