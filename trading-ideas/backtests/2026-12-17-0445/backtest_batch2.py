"""2026-12-17（claude，0445 PT）第二批：r641 因子 MAX（Wang & Zeng 2025）S&P 500 自建 13 因子版 + r641b 只做多高 MAX 因子。
规则见 PRE_REGISTER_batch2.md。用法：python3 backtest_batch2.py r641 r641b ew"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

NAMES = {"r641": "r641-sp500-factor-max", "r641b": "r641b-sp500-factor-max-long-only", "ew": "diag-sp500-13-factor-ew"}
FACT = ["MOM", "STR", "VOL60", "BETA252", "MAX", "H52", "DVOL", "IMOM", "LTR", "SEAS", "IVOL", "SKEW", "AMIHUD"]
HIGH_GOOD = {"MOM", "H52", "IMOM", "SEAS", "AMIHUD"}


def load_dv(C):
    p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "close", "volume"])
    p = p[(p.date >= xe.LOAD_FROM) & (p.date <= "2026-12-10")]
    p["dv"] = p.close * p.volume
    D = p.pivot(index="date", columns="ticker", values="dv").reindex(index=C.index, columns=C.columns)
    return D


def build_factors(C, mem):
    idx = C.index
    R = C.pct_change(fill_method=None)
    D = load_dv(C)
    me_pos = np.where(np.asarray(lib.month_end_mask(idx)))[0]
    jmap = {p: j for j, p in enumerate(me_pos)}
    Rv = R.values; Cv = C.values; Dv = D.values
    spy = R["SPY"].values
    cols = np.array(C.columns); colidx = {t: i for i, t in enumerate(cols)}
    cache = {}

    def signals(d):
        if d in cache:
            return cache[d]
        j = jmap[d]
        names = xe.members_at(mem, idx[d], C.columns)
        ci = np.array([colidx[t] for t in names])
        Pm = lambda k: Cv[me_pos[j - k], ci]
        out = {}
        with np.errstate(all="ignore"):
            out["MOM"] = Pm(1) / Pm(12) - 1
            out["STR"] = Pm(0) / Pm(1) - 1
            r60 = Rv[d - 59:d + 1][:, ci]; s60 = spy[d - 59:d + 1]
            out["VOL60"] = np.nanstd(r60, axis=0) if True else None
            r252 = Rv[d - 251:d + 1][:, ci]; s252 = spy[d - 251:d + 1]
            sm = s252 - s252.mean()
            out["BETA252"] = (np.nan_to_num(r252 - np.nanmean(r252, axis=0)) * sm[:, None]).sum(0) / (sm ** 2).sum()
            out["BETA252"][np.isnan(r252).sum(0) > 20] = np.nan
            out["MAX"] = np.nanmax(Rv[me_pos[j - 1] + 1:d + 1][:, ci], axis=0)
            out["H52"] = Cv[d, ci] / np.nanmax(Cv[d - 251:d + 1][:, ci], axis=0)
            dv60 = np.nanmean(Dv[d - 59:d + 1][:, ci], axis=0)
            out["DVOL"] = dv60
            out["IMOM"] = Pm(7) / Pm(12) - 1
            out["LTR"] = Pm(13) / Pm(60) - 1 if j >= 60 else np.full(len(ci), np.nan)
            seas = [Cv[me_pos[j + 1 - 12 * k], ci] / Cv[me_pos[j - 12 * k], ci] - 1 for k in range(1, 6)] if j >= 60 else None
            out["SEAS"] = np.mean(seas, axis=0) if seas is not None else np.full(len(ci), np.nan)
            sm60 = s60 - s60.mean()
            b60 = (np.nan_to_num(r60 - np.nanmean(r60, axis=0)) * sm60[:, None]).sum(0) / (sm60 ** 2).sum()
            res = r60 - b60[None, :] * s60[:, None]
            out["IVOL"] = np.nanstd(res, axis=0)
            mu = np.nanmean(r60, axis=0); sd = np.nanstd(r60, axis=0)
            out["SKEW"] = np.nanmean((r60 - mu) ** 3, axis=0) / sd ** 3
            out["AMIHUD"] = np.nanmean(np.abs(r60) / Dv[d - 59:d + 1][:, ci], axis=0)
            bad = (np.isnan(r60).sum(0) > 10) | ~np.isfinite(Cv[d, ci])
        for k in out:
            v = np.where(bad | ~np.isfinite(out[k]), np.nan, out[k])
            out[k] = pd.Series(v, index=cols[ci]).dropna()
        cache[d] = out
        return out

    reb = me_pos[(idx[me_pos] >= pd.Timestamp("2006-09-01")) & (idx[me_pos] <= pd.Timestamp("2026-11-30"))]
    F, TN, SO, EN, SZ = {}, {}, {}, {}, {}
    for f in FACT:
        def pick(d, f=f):
            s = signals(d)[f].sort_values()
            n = max(1, int(len(s) / 5))
            lo, hi = list(s.index[:n]), list(s.index[-n:])
            return (hi, lo) if f in HIGH_GOOD else (lo, hi)
        P = xe.run_portfolio(C, reb, pick, long_only=False)
        F[f], TN[f], SO[f], EN[f], SZ[f] = P["gross"], P["turn"], P["short_on"], P["entries"], np.mean(P["sizes"])
        print(f, "ann gross %.2f%%" % (P["gross"].loc["2006-12":"2026-11"].mean() * 252 * 100))
    return pd.DataFrame(F), pd.DataFrame(TN), pd.DataFrame(SO), EN, SZ, reb


def run(VAR, C, mem, built):
    F, TN, SO, EN, SZ, reb = built
    idx = C.index
    W = pd.DataFrame(0.0, index=idx, columns=FACT)   # 权重在调仓日收盘生效，持有到下个调仓日
    picks = {}
    me = [d for d in reb if idx[d] >= pd.Timestamp("2006-11-01")]
    for k, d in enumerate(me[:-1]):
        lo_p = me[k - 1] + 1 if k > 0 else reb[list(reb).index(d) - 1] + 1
        fmax = F.iloc[lo_p:d + 1].max().sort_values()
        w = pd.Series(0.0, index=FACT)
        if VAR == "ew":
            w[:] = 1.0 / len(FACT)
        else:
            w[list(fmax.index[-3:])] = 1 / 3
            if VAR == "r641":
                w[list(fmax.index[:3])] = -1 / 3
        W.iloc[d + 1:me[k + 1] + 1] = w.values
        picks[str(idx[d].date())] = {"long": list(fmax.index[-3:]), "short": list(fmax.index[:3])}
    gross = (W * F).sum(axis=1)
    wnew = W.shift(-1).fillna(0.0)      # 调仓日 d 上新建的权重 = d+1 的持有权重
    wold = W
    chg = (wnew - wold).abs()
    rebday = chg.sum(axis=1) > 0
    turn = ((wnew.abs() * TN).sum(axis=1) + chg.sum(axis=1) * 2) * 1.0
    turn[~rebday & ((wnew.abs() * TN).sum(axis=1) == 0)] = 0.0
    short_on = (W.abs() * SO).sum(axis=1)
    fac_entries = int(((np.sign(wnew) != np.sign(wold)) & (wnew != 0)).loc[cr.START:cr.END].sum().sum())
    entries = int(fac_entries * np.mean(list(SZ.values())) * 2)
    P = {"gross": gross, "turn": turn, "short_on": short_on, "entries": entries, "sizes": [3] * len(me)}
    desc = {"r641": "上月最大日收益最高 3 个因子各 +1/3、最低 3 个各 −1/3",
            "r641b": "只持上月最大日收益最高 3 个因子各 +1/3",
            "ew": "13 因子等权（诊断，不算试验）"}[VAR]
    return cr.finish(C, P, NAMES[VAR], VAR, False,
                     "S&P 500 自建 13 个价格/成交量五分位多空因子（%s）；%s；因子层面开仓 %d 次" % ("、".join(FACT), desc, fac_entries),
                     extra={"factor_picks": picks, "factor_ann_gross": {f: float(F[f].loc[cr.START:cr.END].mean() * 252) for f in FACT}})


if __name__ == "__main__":
    C, mem = xe.load_panel()
    built = build_factors(C, mem)
    for v in (sys.argv[1:] or ["r641"]):
        o = run(v, C, mem, built)
        f = o["full"]; h = o["holdout"]
        print(v, "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"], 4), "beta", round(f["beta"], 2),
              "HO alpha", round(h["alpha_annual"], 4), "HO t", round(h["t_gate"], 2), "tier", o["tier"])
