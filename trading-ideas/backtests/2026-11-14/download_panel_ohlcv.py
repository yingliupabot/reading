"""r16: download OHLCV panel for current S&P 500 constituents (same universe as
r15 panel_close.pkl) for Clenow / Darvas / NR7 / CANSLIM candidates.
Adj Close + OHLC + Volume, 2006-01-01 -> 2026-11-12."""
import pandas as pd, yfinance as yf, time, sys

panel = pd.read_pickle("_work/2026-11-11-daily-digging/panel_close.pkl")
tickers = list(panel.columns)
print("tickers:", len(tickers), flush=True)

# yfinance multi-download in chunks to limit failures
out = {}
failed = []
for i in range(0, len(tickers), 60):
    chunk = tickers[i:i+60]
    try:
        d = yf.download(chunk, start="2006-01-01", end="2026-11-13",
                        auto_adjust=False, progress=False, threads=True)
        if d is None or d.empty:
            failed.extend(chunk); print("chunk empty", i, flush=True); continue
        for t in chunk:
            try:
                sub = d.xs(t, axis=1, level=1) if isinstance(d.columns, pd.MultiIndex) else d
                sub = sub.dropna(how="all")
                if sub.empty or "Adj Close" not in sub.columns:
                    failed.append(t); continue
                out[t] = sub
            except Exception:
                failed.append(t)
        print(f"chunk {i}-{i+len(chunk)} done, have {len(out)}", flush=True)
    except Exception as e:
        print("chunk error", i, repr(e)[:200], flush=True)
        failed.extend(chunk)
    time.sleep(1)

import pickle
with open("panel_ohlcv.pkl", "wb") as f:
    pickle.dump(out, f)
print("saved", len(out), "tickers; failed:", len(failed), failed[:20], flush=True)
