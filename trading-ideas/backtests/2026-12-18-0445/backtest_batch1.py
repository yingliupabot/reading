"""2026-12-18（claude，0445 PT）第一批：r676 异象驱动需求 ADD（Posselt & Kjær 2026，S&P 500 自建 13 特征版）+ r676b 只数新进入；
r677 区间波动率的波动 VoV（Baltussen et al. 2018 的已实现改编）+ r677b 63 日；r678 已实现特质偏度 + r678b 只做多。
规则见 PRE_REGISTER_batch1.md。用法：python3 backtest_batch1.py r676 r676b r677 r677b r678 r678b
13 个特征的算法原样抄自 2026-12-17-0445/backtest_batch2.py 的 signals()。"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

NAMES = {"r676": "r676-sp500-anomaly-driven-demand", "r676b": "r676b-sp500-anomaly-driven-demand-entries",
         "r677": "r677-sp500-range-vol-of-vol", "r677b": "r677b-sp500-range-vol-of-vol-63d",
         "r678": "r678-sp500-idiosyncratic-skewness", "r678b": "r678b-sp500-idiosyncratic-skewness-long"}
FACT = ["MOM", "STR", "VOL60", "BETA252", "MAX", "H52", "DVOL", "IMOM", "LTR", "SEAS", "IVOL", "SKEW", "AMIHUD"]
HIGH_GOOD = {"MOM", "H52", "IMOM", "SEAS", "AMIHUD"}


def load_cols(C, cols):
    p = pd.read_parquet(lib.PRICES, columns=["date", "ticker"] + cols)
    p = p[(p.date >= xe.LOAD_FROM) & (p.date <= "2026-12-10")]
    return {c: p.pivot(index="date", columns="ticker", values=c).reindex(index=C.index, columns=C.columns) for c in cols}


class Ctx:
    def __init__(self, C, mem):
        self.C, self.mem = C, mem
        self.idx = C.index
        self.R = C.pct_change(fill_method=None)
        self.Rv = self.R.values; self.Cv = C.values
        self.spy = self.R["SPY"].values
        self.me_pos = np.where(np.asarray(lib.month_end_mask(self.idx)))[0]
        self.jmap = {p: j for j, p in enumerate(self.me_pos)}
        self.cols = np.array(C.columns); self.colidx = {t: i for i, t in enumerate(self.cols)}
        self._hl = None; self._dv = None; self._sig = {}

    def names(self, d):
        nm = xe.members_at(self.mem, self.idx[d], self.C.columns)
        return nm, np.array([self.colidx[t] for t in nm])

    @property
    def hl(self):
        if self._hl is None:
            x = load_cols(self.C, ["high", "low", "close", "volume"])
            self._hl = x
            self._dv = (x["close"] * x["volume"]).values
        return self._hl

    def signals(self, d):
        """13 个特征，与 2026-12-17-0445/backtest_batch2.py signals() 同一算法。"""
        if d in self._sig:
            return self._sig[d]
        self.hl
        j = self.jmap[d]; names, ci = self.names(d)
        Cv, Rv, spy, me_pos, Dv = self.Cv, self.Rv, self.spy, self.me_pos, self._dv
        Pm = lambda k: Cv[me_pos[j - k], ci]
        out = {}
        with np.errstate(all="ignore"):
            out["MOM"] = Pm(1) / Pm(12) - 1
            out["STR"] = Pm(0) / Pm(1) - 1
            r60 = Rv[d - 59:d + 1][:, ci]; s60 = spy[d - 59:d + 1]
            out["VOL60"] = np.nanstd(r60, axis=0)
            r252 = Rv[d - 251:d + 1][:, ci]; s252 = spy[d - 251:d + 1]
            sm = s252 - s252.mean()
            out["BETA252"] = (np.nan_to_num(r252 - np.nanmean(r252, axis=0)) * sm[:, None]).sum(0) / (sm ** 2).sum()
            out["BETA252"][np.isnan(r252).sum(0) > 20] = np.nan
            out["MAX"] = np.nanmax(Rv[me_pos[j - 1] + 1:d + 1][:, ci], axis=0)
            out["H52"] = Cv[d, ci] / np.nanmax(Cv[d - 251:d + 1][:, ci], axis=0)
            out["DVOL"] = np.nanmean(Dv[d - 59:d + 1][:, ci], axis=0)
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
            out[k] = pd.Series(v, index=self.cols[ci]).dropna()
        self._sig[d] = out
        return out

    def legs(self, d):
        """每个特征的五分位腿：返回 (long_count, short_count) 两个 DataFrame（股票×特征 0/1）。"""
        s = self.signals(d)
        L = {}; S = {}
        for f in FACT:
            x = s[f].sort_values(kind="mergesort")
            n = max(1, int(len(x) / 5))
            lo, hi = set(x.index[:n]), set(x.index[-n:])
            good, bad = (hi, lo) if f in HIGH_GOOD else (lo, hi)
            L[f] = pd.Series(1, index=list(good)); S[f] = pd.Series(1, index=list(bad))
        Ld = pd.DataFrame(L).fillna(0); Sd = pd.DataFrame(S).fillna(0)
        allx = sorted(set().union(*[set(v.index) for v in s.values()]))
        return Ld.reindex(allx).fillna(0), Sd.reindex(allx).fillna(0)


def quint(s, lo_good=True):
    s = s.dropna().sort_index().sort_values(kind="mergesort")
    n = max(1, int(len(s) / 5))
    lo, hi = list(s.index[:n]), list(s.index[-n:])
    return (lo, hi) if lo_good else (hi, lo)


def run(VAR, X, reb):
    idx, Rv, spy = X.idx, X.Rv, X.spy
    if VAR.startswith("r676"):
        prev = {}

        def pick(d):
            k = list(X.me_pos).index(d)
            dp = X.me_pos[k - 1]
            if X.jmap[d] < 61:
                return None, None
            L1, S1 = X.legs(d); L0, S0 = X.legs(dp)
            names, _ = X.names(d)
            com = sorted(set(L1.index) & set(L0.index) & set(names))
            L1, S1, L0, S0 = (z.reindex(com) for z in (L1, S1, L0, S0))
            if VAR == "r676":
                add = (L1.sum(1) - S1.sum(1)) - (L0.sum(1) - S0.sum(1))
            else:
                add = ((L1 == 1) & (L0 == 0)).sum(axis=1) - ((S1 == 1) & (S0 == 0)).sum(axis=1)
            return quint(add.astype(float), lo_good=False)
        lo = False
        desc = ("13 个自建特征五分位腿的净头寸（多头腿 +1、空头腿 −1）月度变化 ADD" if VAR == "r676" else
                "13 个自建特征里本月新进多头腿数 − 新进空头腿数") + "，最高 1/5 多、最低 1/5 空，等权"
    elif VAR.startswith("r677"):
        hl = X.hl
        rng = np.log(hl["high"].values / hl["low"].values)
        rng[~np.isfinite(rng)] = np.nan
        W = 21 if VAR == "r677" else 63
        MINV = 15 if VAR == "r677" else 45

        def pick(d):
            if X.jmap[d] < 13:
                return None, None
            names, ci = X.names(d)
            v = rng[d - W + 1:d + 1][:, ci]
            with np.errstate(all="ignore"):
                mu = np.nanmean(v, 0); sd = np.nanstd(v, 0)
                vov = sd / mu
            ok = (np.isfinite(v).sum(0) >= MINV) & (mu > 0) & np.isfinite(vov)
            return quint(pd.Series(vov[ok], index=X.cols[ci][ok]), lo_good=True)
        lo = False
        desc = "过去 %d 个交易日每日 ln(高/低) 的变异系数（std/mean），最低 1/5 多、最高 1/5 空，等权" % W
    else:
        def pick(d):
            if X.jmap[d] < 13:
                return None, None
            names, ci = X.names(d)
            r = Rv[d - 251:d + 1][:, ci]; s = spy[d - 251:d + 1]
            sk = np.full(len(ci), np.nan)
            for k in range(len(ci)):
                m = np.isfinite(r[:, k]) & np.isfinite(s)
                if m.sum() < 200:
                    continue
                y = r[m, k]; x = s[m]
                xm = x - x.mean(); b = (xm * (y - y.mean())).sum() / (xm ** 2).sum()
                e = y - y.mean() - b * xm
                sd = e.std()
                if sd > 0:
                    sk[k] = (e ** 3).mean() / sd ** 3
            return quint(pd.Series(sk, index=X.cols[ci]), lo_good=True)
        lo = VAR == "r678b"
        desc = "过去 252 个交易日市场模型残差偏度最低 1/5 " + ("等权做多（满仓）" if lo else "多、最高 1/5 空，等权")
    P = xe.run_portfolio(X.C, reb, pick, long_only=lo)
    return cr.finish(X.C, P, NAMES[VAR], VAR, lo, desc)


def run_first6(C, mem, X):
    """r676c：r676 信号，只持有每月前 6 个交易日（PRE_REGISTER_rescue.md）。"""
    idx = C.index
    me = X.me_pos
    me = me[(idx[me] >= pd.Timestamp("2006-11-01")) & (idx[me] <= pd.Timestamp(cr.END))]
    reb = []
    for d in me:
        reb += [d, d + 6]
    reb = np.array(sorted(set(p for p in reb if p < len(idx))))
    exit_days = set(d + 6 for d in me)

    def pick(d):
        if d in exit_days:
            return None, None
        k = list(X.me_pos).index(d); dp = X.me_pos[k - 1]
        L1, S1 = X.legs(d); L0, S0 = X.legs(dp)
        names, _ = X.names(d)
        com = sorted(set(L1.index) & set(L0.index) & set(names))
        L1, S1, L0, S0 = (z.reindex(com) for z in (L1, S1, L0, S0))
        add = (L1.sum(axis=1) - S1.sum(axis=1)) - (L0.sum(axis=1) - S0.sum(axis=1))
        return quint(add.astype(float), lo_good=False)
    P = xe.run_portfolio(C, reb, pick, long_only=False)
    # 每次建仓已记两腿各 1（prev 为 None）；平仓日补记两腿各 1
    for d in exit_days:
        if d < len(idx) and P["short_on"].iloc[d] > 0:
            P["turn"].iloc[d] += 2.0
    spy_d = C["SPY"].pct_change(fill_method=None).fillna(0.0)
    closes = C[["SPY"]]
    name = "r676c-sp500-anomaly-driven-demand-first6d"
    BORROW = cr.BORROW

    def build(b):
        return P["gross"] - b / 1e4 * P["turn"] - P["short_on"] * BORROW / 252

    def run(b, cs=None):
        return lib.evaluate(build(b), spy_d, closes, cr.START, cr.END, "D", name, turnover=P["turn"],
                            n_trades=P["entries"], n_eff=450, cost_bps=b, cost_sensitivity=cs,
                            borrow_fee_ann=BORROW, has_short_leg=True, self_financing=True)
    cs = lib.run_cost_stress(lambda b: run(b))
    out = run(5, cs)
    g = lib.evaluate(build(0) + P["short_on"] * BORROW / 252, spy_d, closes, cr.START, cr.END, "D", name + "_gross",
                     turnover=P["turn"], n_trades=P["entries"], n_eff=450, cost_bps=0, self_financing=True)
    import os
    os.remove(os.path.join(lib.HERE, "returns_%s_gross.csv" % name))
    net = build(5).loc[cr.START:cr.END]
    yr = (1 + net).groupby(lambda x: x.year).prod() - 1
    out.update({"variant": "r676c", "rebalances": len(me), "avg_leg_size": float(np.mean(P["sizes"])),
                "stock_entries": P["entries"],
                "gross_0bps": {"t_gate": g["full"]["t_gate"], "alpha_annual": g["full"]["alpha_annual"],
                               "holdout_alpha_annual": g["holdout"]["alpha_annual"], "holdout_t": g["holdout"]["t_gate"],
                               "sharpe": g["segments"]["full"]["sharpe"], "tier": g["tier"]},
                "yearly_net": {str(k): float(v) for k, v in yr.items()},
                "notes_impl": "零成本多空（self_financing），空头借券费 GC 0.5%/年只在持仓日计提；r676 的 ADD 信号，月末收盘建仓、持有 6 个交易日后平仓，其余日子空仓；建仓、平仓各记全额换手"})
    lib.write(name, out)
    print("gross:", out["gross_0bps"])
    return out


if __name__ == "__main__":
    C, mem = xe.load_panel()
    reb = cr.rebalance_positions(C.index)
    X = Ctx(C, mem)
    for v in (sys.argv[1:] or ["r676"]):
        if v == "r676c":
            o = run_first6(C, mem, X); f = o["full"]; h = o["holdout"]
            print(v, "t", round(f["t_gate"], 2), "HO alpha", round(h["alpha_annual"], 4), "HO t", round(h["t_gate"], 2), "tier", o["tier"]); continue
        o = run(v, X, reb)
        f = o["full"]; h = o["holdout"]
        print(v, "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"], 4), "beta", round(f["beta"], 2),
              "HO alpha", round(h["alpha_annual"], 4), "HO t", round(h["t_gate"], 2), "tier", o["tier"], flush=True)
