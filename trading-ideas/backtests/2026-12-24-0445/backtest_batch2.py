"""batch2：规则见 PRE_REGISTER_batch2.md。用法：WORK=... python3 backtest_batch2.py"""
import backtest_batch1_retest as b1
from backtest_batch1_retest import *


def daily_bars(sym):
    d = D[sym]; k = sorted(d)
    return pd.DataFrame({"o": [d[x]["Open"][0] for x in k], "h": [d[x]["High"].max() for x in k], "l": [d[x]["Low"].min() for x in k],
                         "c": [d[x]["Close"][-1] for x in k]}, index=k)


def orb(atr_stop):
    def sim(cb, late):
        d = D["TQQQ"]; idx, q, s, rf = grid(B["QQQ"]); r = pd.Series(rf, index=idx); n = 0; held = []
        dd = daily_bars("TQQQ"); pc = dd.c.shift(1)
        atr = pd.concat([dd.h - dd.l, (dd.h - pc).abs(), (dd.l - pc).abs()], axis=1).max(axis=1).rolling(14).mean().shift(1)
        for x in idx:
            g = d[x]; O, H, L, C = g["Open"], g["High"], g["Low"], g["Close"]
            if C[0] == O[0] or (atr_stop and not atr[x] == atr[x]): continue
            k = 1 if C[0] > O[0] else -1; i = 2 if late else 1; e = O[i]; last = len(O) - 1; n += 2
            stop = e - k * 0.05 * atr[x] if atr_stop else (L[0] if k > 0 else H[0]); R = (e - stop) * k
            sh = min(0.01 / max(abs(R), 1e-9), 4 / e); tgt = None if atr_stop else e + k * 10 * R; px = None
            if R <= 0:
                r[x] -= 2 * cb / 1e4 * sh * e; continue
            for j in range(i, last + 1):
                st = L[j] <= stop if k > 0 else H[j] >= stop; tg = tgt is not None and (H[j] >= tgt if k > 0 else L[j] <= tgt)
                if st or tg:
                    lv = stop if st else tgt
                    if late: px = O[j + 1] if j < last else C[j]
                    else:
                        gap = j > i and ((O[j] - lv) * k <= 0 if st else (O[j] - lv) * k >= 0); px = O[j] if gap else lv
                    break
            if px is None: px, j = C[last], last
            r[x] += k * sh * (px - e) - cb / 1e4 * sh * (e + px) - (BORROW * sh * e if k < 0 else 0); held.append((j - i + 1) / len(O))
        return r, n, float(np.mean(held))
    return sim


def noise(sym, voltarget):
    def sim(cb, late):
        d = D[sym]; idx, q, s, rf = grid(B[sym]); r = pd.Series(rf, index=idx); n = 0; held = []; lag = 2 if late else 1
        dd = daily_bars(sym); sig = dd.c.pct_change().rolling(14).std().shift(1)
        ks = list(range(5, 78, 6))[:12]             # 10:00(bar 5 收完) ... 15:30(bar 71 收完)
        mv = pd.DataFrame({k: [abs(d[x]["Close"][k] / d[x]["Open"][0] - 1) if len(d[x]["Close"]) > k else np.nan for x in dd.index] for k in ks}, index=dd.index)
        sg = mv.rolling(14, min_periods=10).mean().shift(1)
        for x in idx:
            if not (sig[x] == sig[x] and sg.loc[x, 5] == sg.loc[x, 5]): continue
            g = d[x]; O, H, L, C, V = (g[c] for c in ("Open", "High", "Low", "Close", "Volume")); m = len(O); pc = dd.c.shift(1)[x]
            vw = np.cumsum((H + L + C) / 3 * V) / np.cumsum(V); sh = (min(4, 0.02 / sig[x]) if voltarget else 1.0) / O[0]
            pos = want = 0; ent = i0 = 0; pnl = 0.0; todo = {}
            for j in range(m):
                if j in todo:
                    tg = todo.pop(j)
                    if pos:
                        pnl += pos * sh * (O[j] - ent) - cb / 1e4 * sh * (ent + O[j]) - (BORROW * sh * ent if pos < 0 else 0); n += 2; held.append((j - i0) / m); pos = 0
                    if tg: pos, ent, i0 = tg, O[j], j
                if j in ks and j + lag <= m - 1 and sg.loc[x, j] == sg.loc[x, j]:
                    ub = max(O[0], pc) * (1 + sg.loc[x, j]); lb = min(O[0], pc) * (1 - sg.loc[x, j]); nw = want
                    if want > 0 and C[j] < max(ub, vw[j]): nw = 0
                    if want < 0 and C[j] > min(lb, vw[j]): nw = 0
                    if nw == 0: nw = 1 if C[j] > ub else -1 if C[j] < lb else 0
                    if want and nw == want and ((want > 0 and C[j] < max(ub, vw[j])) or (want < 0 and C[j] > min(lb, vw[j]))): nw = 0
                    if nw != want: want = nw; todo[j + lag] = nw
            if pos:
                pnl += pos * sh * (C[-1] - ent) - cb / 1e4 * sh * (ent + C[-1]) - (BORROW * sh * ent if pos < 0 else 0); n += 2; held.append((m - i0) / m)
            r[x] += pnl
        return r, n, float(np.mean(held))
    return sim


def lasthalf(both):
    def sim(cb, late):
        d = D["SPY"]; idx, q, s, rf = grid(B["SPY"]); r = pd.Series(rf, index=idx); n = 0; pc = daily_bars("SPY").c.shift(1)
        for x in idx:
            g = d[x]; O, C = g["Open"], g["Close"]
            if len(O) < 78 or not pc[x] == pc[x]: continue
            k = np.sign(C[5] / pc[x] - 1); k2 = np.sign(C[71] / C[65] - 1)
            if k == 0 or (both and k2 != k): continue
            e = O[73 if late else 72]; r[x] += k * (C[77] / e - 1) - 2 * cb / 1e4 - (BORROW if k < 0 else 0); n += 2
        return r, n, 6 / 78
    return sim


if __name__ == "__main__":
    B = {k: bars(k) for k in ("SPY", "QQQ", "TQQQ")}; D = {k: by_day(v) for k, v in B.items()}
    b1.B, b1.D, b1.TQ = B, D, B["TQQQ"].groupby("day")["Close"].last().pct_change()
    finish("r913-tqqq-5min-orb-original", "TQQQ", orb(False), ["TQQQ"], "2023-04-10")
    finish("r913b-tqqq-5min-orb-atr-stop", "TQQQ", orb(True), ["TQQQ"], "2023-04-10", start="2016-12-19")
    finish("r914-spy-noise-area-vwap-voltarget", "SPY", noise("SPY", True), ["SPY"], "2024-05-10", start="2016-12-19")
    finish("r13-noise-area-nq", "QQQ", noise("QQQ", False), ["QQQ"], "2026-10-18", start="2016-12-19")
    finish("r915-spy-last-half-hour-momentum", "SPY", lasthalf(False), ["SPY"], "2014-08-21")
    finish("r915b-spy-last-half-hour-momentum-both", "SPY", lasthalf(True), ["SPY"], "2014-08-21")
