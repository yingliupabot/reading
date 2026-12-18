"""FF5+Mom 因子加载器（Ken French 数据图书馆，免费、无需 key）。

频率须与策略频率一致：月频策略用月度因子，日频用日度因子。
回归里的市场因子用 Mkt-RF（不是 SPY 超额收益）。

数据源（Dartmouth 官网直下 zip，实测 2026-12-08/09 本机可达，约 1 秒/文件）：
  日度 FF5  : F-F_Research_Data_5_Factors_2x3_daily_CSV.zip（Mkt-RF/SMB/HML/RMW/CMA/RF）
  日度 Mom  : F-F_Momentum_Factor_daily_CSV.zip（Mom）
  月度 FF5  : F-F_Research_Data_5_Factors_2x3_CSV.zip
  月度 Mom  : F-F_Momentum_Factor_CSV.zip
实测滞后（2026-12-08 拉取时）：日度文件止于 2026-10-30，月度文件止于 2026-10，
即最新约 5 周/1 个月缺失——月频策略的最近 1–2 个月常无因子数据，见 factors_for_periods
的 last-value 补规则。

缓存/下载约定（复用 gate.py 的模式，不另复制下载逻辑）：
  缓存优先：cache_dir 里有缓存文件就不下载；
  无缓存时现下载 zip；下载失败时抛 RuntimeError，不静默用旧数据。
  （缓存文件本身是“显式使用旧数据”，source 会报 "cache"，调用方须看 last_date 判断滞后。）
滞后处理与 RF 同规则：文件最后一个日期/月份之后，沿用最后一个值（last-value 补），
并在 factors_for_periods 的返回值里报补值期数 filled。注意：补因子收益比补 RF 更可疑
（因子收益波动远大于 RF），filled>0 时须在结果里写明，月度策略尤其如此。

只依赖 numpy + 标准库（下载逻辑复用 gate.download_zip_text）。
"""
import csv, datetime, io, os
import numpy as np

import gate

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
URLS = {
    ("D", "ff5"): BASE + "F-F_Research_Data_5_Factors_2x3_daily_CSV.zip",
    ("D", "mom"): BASE + "F-F_Momentum_Factor_daily_CSV.zip",
    ("M", "ff5"): BASE + "F-F_Research_Data_5_Factors_2x3_CSV.zip",
    ("M", "mom"): BASE + "F-F_Momentum_Factor_CSV.zip",
}
CACHE_NAMES = {
    ("D", "ff5"): "ff5_daily.csv",
    ("D", "mom"): "mom_daily.csv",
    ("M", "ff5"): "ff5_monthly.csv",
    ("M", "mom"): "mom_monthly.csv",
}
FACTOR_NAMES = ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom"]
# FF 文件里的缺失值标记
MISSING = -99.99


def parse_ff_csv(raw, freq):
    """解析一份 Ken French 因子 CSV 文本。
    freq "D"：数据行以 8 位 YYYYMMDD 开头；"M"：以 6 位 YYYYMM 开头
    （月度文件后半段是年度汇总，4 位年份行直接跳过）。
    列名取自表头行（以 "," 开头的行）；值是百分比，转小数；-99.99 记为 nan。
    返回 (dates: list[date], {因子名: np.array})；RF 列也保留（键 "RF"）。"""
    rows = list(csv.reader(io.StringIO(raw)))
    header = None
    for r in rows:
        if r and r[0].strip() == "" and len(r) >= 2:
            header = [c.strip() for c in r[1:]]
            break
    if not header:
        raise RuntimeError("因子文件找不到表头行")
    dates, cols = [], {h: [] for h in header}
    width = 8 if freq == "D" else 6
    for r in rows:
        if not r or not r[0].strip().isdigit() or len(r[0].strip()) != width:
            continue
        d = r[0].strip()
        dt = (datetime.datetime.strptime(d, "%Y%m%d").date() if freq == "D"
              else datetime.datetime.strptime(d, "%Y%m").date())
        dates.append(dt)
        for h, v in zip(header, r[1:]):
            try:
                f = float(v)
            except ValueError:
                f = float("nan")
            cols[h].append(float("nan") if abs(f - MISSING) < 1e-9 else f / 100.0)
    if len(dates) < 100:
        raise RuntimeError("因子文件解析出的行数不对：%d" % len(dates))
    return dates, {h: np.array(v, float) for h, v in cols.items()}


def _load_one(freq, kind, cache_dir=None, force_refresh=False):
    """加载一份因子文件。返回 (dates, {名: array}, source)。
    source="cache"（用了缓存文件）或 "dartmouth"（现下载）。无缓存且下载失败时抛错。"""
    cache_path = os.path.join(cache_dir, CACHE_NAMES[(freq, kind)]) if cache_dir else None
    if cache_path and os.path.exists(cache_path) and not force_refresh:
        raw = open(cache_path, encoding="latin-1").read()
        dates, cols = parse_ff_csv(raw, freq)
        return dates, cols, "cache"
    try:
        raw = gate.download_zip_text(URLS[(freq, kind)])
    except Exception as e:
        raise RuntimeError("下载因子文件失败（%s %s）：%r；无缓存可用，不静默用旧数据"
                           % (freq, kind, e))
    if cache_path:
        os.makedirs(cache_dir, exist_ok=True)
        open(cache_path, "w", encoding="latin-1").write(raw)
    dates, cols = parse_ff_csv(raw, freq)
    return dates, cols, "dartmouth"


def load_factors(freq="D", cache_dir=None, force_refresh=False):
    """加载 FF5+Mom（日度 freq="D" 或月度 freq="M"）。
    返回 dict：{"freq", "dates"（因子日期列表）, "factors"（{名: np.array}，含 Mkt-RF/
    SMB/HML/RMW/CMA/Mom/RF）, "last_date", "sources"（{"ff5":..,"mom":..}）}。
    值是小数超额收益（Mkt-RF 等列本身就是超额收益；RF 列是当期无风险收益）。"""
    if freq not in ("D", "M"):
        raise ValueError('freq 须为 "D" 或 "M"')
    d5, c5, s5 = _load_one(freq, "ff5", cache_dir, force_refresh)
    dm, cm, sm = _load_one(freq, "mom", cache_dir, force_refresh)
    if d5 != dm:
        # 两份文件的日期轴理应一致；不一致时以 FF5 为准，Mom 按日期对齐（缺失记 nan）
        m_map = dict(zip(dm, cm.get("Mom", cm.get("mom", []))))
        mom = np.array([m_map.get(d, float("nan")) for d in d5], float)
    else:
        mom = cm.get("Mom", cm.get("mom"))
        if mom is None:
            raise RuntimeError("Mom 文件找不到 Mom 列：%s" % (list(cm.keys()),))
    factors = dict(c5)
    factors["Mom"] = np.asarray(mom, float)
    return {"freq": freq, "dates": d5, "factors": factors,
            "last_date": d5[-1], "sources": {"ff5": s5, "mom": sm}}


def factors_for_periods(dates, loaded, first_period_days=None):
    """把因子对齐到策略的每一期。dates 是每期期末日期（date，升序）；loaded 是 load_factors 的返回。
    日度：取该日期当天的因子值；月度：取该 YYYYMM 的月度因子值。
    文件最后一个日期/月份之后沿用最后一个值（last-value 补），返回 (dict{名: np.array}, filled)，
    filled 是补值期数。某期之前完全没有因子数据时抛错（不静默补 0）。
    注意：月度文件后半段年度行已在解析时跳过；Mom 列名在日度/月度文件里分别是 "Mom"/"Mom"。"""
    dates = [d.date() if isinstance(d, datetime.datetime) else d for d in dates]
    fdates = loaded["dates"]
    factors = loaded["factors"]
    freq = loaded["freq"]
    import bisect
    out = {k: [] for k in FACTOR_NAMES + ["RF"]}
    filled = 0
    for d in dates:
        if freq == "D":
            i = bisect.bisect_right(fdates, d) - 1
        else:
            key = datetime.date(d.year, d.month, 1)
            keys = [datetime.date(x.year, x.month, 1) for x in fdates]
            i = bisect.bisect_right(keys, key) - 1
        if i < 0:
            raise RuntimeError("因子数据在 %s 之前没有值，无法对齐" % (d,))
        if freq == "M":
            # 月度只按（年，月）比较：期尾日期（如 2026-10-31）晚于文件末行日期
            # （当月 1 日，如 2026-10-01）是正常的，不能把已公布月份计为补值。
            # 只有（年，月）严格晚于文件末月时，才是 last-value 补。
            if (d.year, d.month) > (fdates[-1].year, fdates[-1].month):
                filled += 1
        elif d > fdates[-1]:
            filled += 1
        for k in out:
            out[k].append(factors[k][i])
    return {k: np.array(v, float) for k, v in out.items()}, filled


def rf_monthly_for_periods(dates, loaded):
    """月度策略的 RF：取每月 RF 列的值（last-value 补，与 factors_for_periods 同规则）。
    返回 (np.array, filled)。日度 loaded 传进来会抛错——日度策略用 gate.rf_for_periods。"""
    if loaded["freq"] != "M":
        raise ValueError("rf_monthly_for_periods 只接受月度因子（freq='M'）")
    fac, filled = factors_for_periods(dates, loaded)
    return fac["RF"], filled
