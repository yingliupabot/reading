"""Build 2026-12-19 catalog update on top of catalog_live.json (1090 entries)."""
import json

cat = json.load(open("catalog_live.json"))
ideas = cat["ideas"]
by_id = {i["id"]: i for i in ideas}
TODAY = "2026-12-19"


def res(rid):
    return json.load(open(f"results_{rid}.json"))


def result_block(o, trades):
    seg = o["segments"]
    cs = o.get("cost_sensitivity", {})
    return {
        "sample": f'{o["window"]["start"]}->{o["window"]["end"]}',
        "sharpe": round(seg["full"]["sharpe"], 3),
        "baseline_sharpe": round(seg["full"]["spy_sharpe"], 3),
        "strategy": f'{o["cumulative"]["strategy_total"]*100:+.2f}%',
        "baseline": f'{o["cumulative"]["spy_total"]*100:+.2f}%',
        "excess_pp": round((o["cumulative"]["strategy_total"] - o["cumulative"]["spy_total"]) * 100, 2),
        "excess_ann_pp": round((o["annualized"]["strategy"] - o["annualized"]["spy"]) * 100, 2),
        "max_dd": f'{o["max_drawdown"]["strategy"]*100:.2f}%',
        "trades": trades,
        "segments": json.loads(json.dumps(seg, default=str).replace("NaN","null")),
        "alpha_t": round(o["full"]["t_gate"], 2),
        "alpha_ols": round(o["full"]["t_ols"], 2),
        "alpha_nw": round(o["full"]["t_nw"], 2),
        "alpha_ann": round(o["full"]["alpha_annual"] * 100, 2),
        "beta": round(o["full"]["beta"], 3),
        "holdout_t": round(o["holdout"]["t_gate"], 2),
        "holdout_alpha_ann": round(o["holdout"]["alpha_annual"] * 100, 2),
        "holdout_sharpe": round(seg["holdout"]["sharpe"], 3),
        "dsr": None, "spa_p": None, "pbo": None,
        "ff_alpha_ann": o["ff"]["ff_alpha_ann"] if o.get("ff") else None,
        "ff_alpha_t": round(o["ff"]["ff_alpha_t"], 2) if o.get("ff") else None,
        "factor_tilt": o["ff"]["factor_tilt"] if o.get("ff") else None,
        "cost_stress_tier": cs.get("10", {}).get("tier"),
        "turnover_per_year": round(o.get("turnover_per_year", 0), 2),
        "cost_drag_bps_per_year": round(o.get("turnover_per_year", 0) * 5, 1),
        "gate_tier": o["tier"],
        "label": o.get("label"),
        "cash_convention": o.get("cash_convention"),
    }


def notes_text(rid, o, meta):
    seg = o["segments"]
    cs = o.get("cost_sensitivity", {})

    def sh(k):
        v = seg.get(k, {})
        return f'{v.get("sharpe", float("nan")):.2f} 对 SPY {v.get("spy_sharpe", float("nan")):.2f}'

    tier = o["tier"]
    txt = ""
    if meta.get("blocked"):
        txt += f'【blocked 探索性】腿次 {meta["trades"]}<100，不算合规结论。探索性 t={o["full"]["t_gate"]:.2f}。标签「{o.get("label")}」。\n\n'
    elif tier == "candidate":
        txt += (f'【候选】全窗口 alpha t 值 {o["full"]["t_gate"]:.2f}，在 2 到 3 之间，'
                f'离 3 差 {3 - o["full"]["t_gate"]:.2f}。标签「{o.get("label")}」。'
                f'候选不算 win、不写研读笔记页、不给交易建议。\n\n')
    txt += (f'{TODAY} 全猎场第十六轮（muse；规则跑前写进 PRE_REGISTER，见 backtests/2026-12-19/；'
            f'现行门 v2026-12-09，gate.py evaluate(n_eff=450)，win 门槛 3.69）。'
            f'亲戚 {", ".join(meta["relatives"])}。\n')
    txt += (f'窗口 {o["window"]["start"]}→{o["window"]["end"]}（{o["window"]["n_periods"]} 期，'
            f'分割点 {o["window"]["split_date"]}）。全窗口 alpha 年化 {o["full"]["alpha_annual"]*100:+.2f}%、'
            f'beta {o["full"]["beta"]:.2f}、相关 {o["full"].get("corr", float("nan")):.2f}、'
            f't_ols {o["full"]["t_ols"]:.2f} / t_nw {o["full"]["t_nw"]:.2f}，t={o["full"]["t_gate"]:.2f}（门 3.69）；'
            f'留出段 alpha 年化 {o["holdout"]["alpha_annual"]*100:+.2f}%、t {o["holdout"]["t_gate"]:.2f}、'
            f'Sharpe {seg["holdout"]["sharpe"]:.2f}；10bps t {cs.get("10", {}).get("t_gate", float("nan")):.2f}'
            f'（留出 t {cs.get("10", {}).get("holdout_t", float("nan")):.2f}）、'
            f'20bps t {cs.get("20", {}).get("t_gate", float("nan")):.2f}。标签「{o.get("label")}」。\n')
    txt += (f'分段 Sharpe（rf=0）：筛选 {sh("screen")}；留出 {sh("holdout")}；熊市 {sh("bear")}；'
            f'非熊市 {sh("non_bear")}；全窗 {sh("full")}。'
            f'累计（累计口径）{o["cumulative"]["strategy_total"]*100:+.1f}% 对 SPY {o["cumulative"]["spy_total"]*100:+.1f}%，'
            f'年化 {o["annualized"]["strategy"]*100:+.2f}%/年 对 {o["annualized"]["spy"]*100:+.2f}%/年，'
            f'最大回撤 {o["max_drawdown"]["strategy"]*100:.1f}% 对 SPY {o["max_drawdown"]["spy"]*100:.1f}%。'
            f'腿次 {meta["trades"]}，换手 {o.get("turnover_per_year", 0):.2f}/年。'
            f'现金口径：{o.get("cash_convention")}。\n')
    if o.get("ff"):
        txt += f'FF6 alpha 年化 {o["ff"]["ff_alpha_ann"]*100:+.2f}%、t={o["ff"]["ff_alpha_t"]:.2f}，factor_tilt={str(o["ff"]["factor_tilt"]).lower()}。\n'
    txt += f'缺陷：{meta["flaw"]}\n'
    if meta.get("death"):
        txt += f'死因：{meta["death"]}\n'
    if meta.get("rescue"):
        txt += f'抢救：{meta["rescue"]}\n'
    txt += f'代码：trading-ideas/backtests/2026-12-19/（results_{rid}.json）。'
    return txt


M = {
"r424": dict(title="Momentum Based Balancing Model #4 drop-two-weakest（Virag 2014 原版）",
source="paper", source_name="Virag NAAIM Wagner Award 2014",
url="https://www.naaim.org/wp-content/uploads/2014/04/00H_Mark_Virag_Momentum-Based-Balancing.pdf",
claim="9 只 ETF+现金按上月收益减第二弱者后 pro-rata 配权，月调",
relatives=["r358-mama-bear","r359-papa-bear","r7-gtaa-absolute-momentum"], family="virag-mbb", trials=4,
flaw="catalog 旧标题 top-4 系转述错误，本轮按原版更正；1 月回望换手高；2014 发表、2006-2014 段样本内",
death="全窗口 t0.19 离候选线差 1.81，留出段 alpha -5.62%/年 t-1.91；1 月相对排名预测力在 2020 后反转",
rescue="同批预注册 Model #2/#3（r424b/r424c）+ 三月回望版 r424d，全 killed，家族关闭",
stype="配置轮动", freq="月频", asset="多资产ETF"),
"r424b": dict(title="Momentum Based Balancing Model #2 winners-only（Virag 2014）",
source="paper", source_name="Virag NAAIM Wagner Award 2014",
url="https://www.naaim.org/wp-content/uploads/2014/04/00H_Mark_Virag_Momentum-Based-Balancing.pdf",
claim="只给上月正收益 ETF pro-rata 配权，不持现金，全负月沿用上月权重",
relatives=["r424-momentum-based-balancing"], family="virag-mbb", trials=4,
flaw="作者自报最佳版（年化 13.2%）；换手 13 倍/年",
death="t1.05 离候选线差 0.95，留出段 alpha -3.82%/年 t-1.16；作者样本（2004-2014）外失效",
rescue="家族四版全测完关闭，不再救",
stype="配置轮动", freq="月频", asset="多资产ETF"),
"r424c": dict(title="Momentum Based Balancing Model #3 drop-one-loser（Virag 2014）",
source="paper", source_name="Virag NAAIM Wagner Award 2014",
url="https://www.naaim.org/wp-content/uploads/2014/04/00H_Mark_Virag_Momentum-Based-Balancing.pdf",
claim="9 只 ETF+现金按上月收益减最弱者后 pro-rata 配权",
relatives=["r424-momentum-based-balancing"], family="virag-mbb", trials=4,
flaw="同 r424",
death="t0.24，留出段 alpha -5.23%/年 t-1.95",
rescue="家族关闭",
stype="配置轮动", freq="月频", asset="多资产ETF"),
"r424d": dict(title="Momentum Based Balancing Model #4 三月回望抢救版（Virag 2014）",
source="paper", source_name="Virag NAAIM Wagner Award 2014",
url="https://www.naaim.org/wp-content/uploads/2014/04/00H_Mark_Virag_Momentum-Based-Balancing.pdf",
claim="Model #4 改 3 月回望（作者原文敏感性版）",
relatives=["r424-momentum-based-balancing"], family="virag-mbb", trials=4,
flaw="抢救版；同 r424",
death="t0.80，留出段 alpha -4.17%/年 t-1.43；回望拉长只减轻不逆转",
rescue="已是抢救版，家族关闭",
stype="配置轮动", freq="月频", asset="多资产ETF"),
"r436": dict(title="格雷厄姆指数股债动态仓位 沪深300/国债ETF",
source="paper", source_name="吴紫璇《金融》2026 股债利差模型",
url="https://pdf.hanspub.org/fin_1141354.pdf",
claim="G=(1/PE-TTM)/10年国债收益率，股票仓位 clip(G-1,0,1)，3% 缓冲调仓",
relatives=["r15-fed-model","r286-rsrs-csi500-timing"], family="graham-index-cn", trials=1, blocked=True,
flaw="PE 月频滞后一月生效；SPY 基准日历日 ffill 对齐（时区错位）；原文缓冲公式只印单边、按双边取绝对值；G 长期>2 致平均股票仓位 98.8%，信号近乎不触发",
death="腿次 59<100 判 blocked；探索性 t0.76、留出 t0.17，就算腿数够也不过",
rescue="不为凑腿数改缓冲阈值，放弃",
stype="宏观择时", freq="日频", asset="沪深300/国债ETF"),
"r614": dict(title="Morgan Stanley MAP Trend QIS 指数（Annex A 复现）",
source="paper", source_name="MS 424B2 Annex A",
url="https://www.sec.gov/Archives/edgar/data/895421/000183988222004429/ms4283_424b2-02345.htm",
claim="20 ETF risk-budget/波动 base 权重×趋势信号(0/0.5/1)，5% 波动目标，日调，余量 2 年美债",
relatives=["r504-gs-momentum-builder-qis","r427-caa-defensive","r428-caa-offensive"], family="qis-vol-target", trials=2,
flaw="base 权重相关性调整公式未公开、按 risk_budget/波动近似；SHY 代理 2 年美债指数；服务费 0.85%/年未扣；指数 2017 建立整窗偏样本内；动态宇宙（USMV 2011 入池）",
death="t-1.81，留出 alpha -5.93%/年 t-3.53；日调换手 64 倍/年成本拖累约 3.2%/年，10bps t-5.52",
rescue="月调版 r614b",
stype="配置轮动", freq="日频", asset="多资产ETF"),
"r614b": dict(title="MAP Trend 月调抢救版",
source="paper", source_name="MS 424B2 Annex A",
url="https://www.sec.gov/Archives/edgar/data/895421/000183988222004429/ms4283_424b2-02345.htm",
claim="r614 改每月末决策月内持有",
relatives=["r614-ms-map-trend-qis"], family="qis-vol-target", trials=2,
flaw="同 r614 近似口径",
death="t1.44 离候选线差 0.56，留出 alpha -3.05%/年 t-2.69；降频救回成本但信号留出段为负",
rescue="已是抢救版，QIS 波动目标家族关闭",
stype="配置轮动", freq="月频", asset="多资产ETF"),
"r615": dict(title="JPMorgan ETF Efficiente 5 改编版（12 ETF 6 月收益最大化+5% 波动约束）",
source="paper", source_name="JPMorgan ETF Efficiente 5 Index",
url="https://www.sec.gov/Archives/edgar/data/19617/000095010312000065/crt_dp28011-fwp.pdf",
claim="月调优化：max 过去 6 月收益，波动≤5%，每 ETF≤25%（集中度上限未公开、改编冻结），余现金",
relatives=["r427-caa-defensive","r504-gs-momentum-builder-qis","r614-ms-map-trend-qis"], family="qis-vol-target", trials=1,
flaw="改编版非复现：原版集中度限制未公开；优化器对 6 月收益估计误差极敏感",
death="t1.06，留出 alpha -0.11%/年 t-0.06；纯收益最大化优化器无样本外边",
rescue="改波动目标是调参，放弃；优化器配置家族关闭",
stype="配置轮动", freq="月频", asset="多资产ETF"),
"r635": dict(title="SetupAlpha SPY/GLD/TLT 三周期动量轮动+SHY盾",
source="community", source_name="SetupAlpha RealTest 代码",
url="https://setupalpha.com/blogs/learn/realtest-gold-spy-rotation-tlt-jnk-leveraged-etf-tqqq-code",
claim="月末 (ROC63+126+252)/3 最高且>0 全仓，否则 SHY",
relatives=["r364-defense-first","r18-daa","r350-composite-dual-momentum"], family="setupalpha-rotation", trials=1,
flaw="top-1 集中；2026-11 发表整窗样本内；原文 newMonth 首日成交、本版月末决策近似；FF t1.66 factor_tilt",
death="", rescue="候选不抢救不调参，等新数据升档",
stype="动量/趋势", freq="月频", asset="SPY/GLD/TLT"),
"r673": dict(title="QuantConnect 效率比分组轮动+固定底仓",
source="community", source_name="QuantConnect shared backtest",
url="https://www.quantconnect.cloud/backtest/038ff1db75fcaee78bc0a9207da30995",
claim="120 日效率比分组选股+10%/只，底仓 52%，21 日或集合变化再平衡",
relatives=["r508-cross-asset-momentum-corr-short-hedge"], family="qc-efficiency", trials=2,
flaw="规则据 QC 摘要复原；权重日内漂移以目标权重近似；原回测仅 2021-2026",
death="t2.40 候选区但留出 t0.62<1.0，10bps t1.90；集合变化触发换手 11.8 倍/年",
rescue="仅 21 日调仓版 r673b",
stype="动量/趋势", freq="日频", asset="多资产ETF"),
"r673b": dict(title="QC 效率比仅 21 日调仓抢救版",
source="community", source_name="QuantConnect shared backtest",
url="https://www.quantconnect.cloud/backtest/038ff1db75fcaee78bc0a9207da30995",
claim="r673 去掉集合变化触发、只每 21 交易日再平衡",
relatives=["r673-qc-efficiency-ratio-rotation"], family="qc-efficiency", trials=2,
flaw="同 r673；t2.99 离暂定线 3.0 差 0.01 但留出段不过",
death="t2.99 候选区、10bps t2.90 候选档，但留出 t0.80<1.0 死第二关（差 0.20）",
rescue="已是抢救版；只能靠新数据延长，不调参",
stype="动量/趋势", freq="日频", asset="多资产ETF"),
"r681": dict(title="KH-002 TIP 门控跨资产轮动（Tactfolio @koryhoang）",
source="community", source_name="Tactfolio KH-002 v2",
url="https://tactfolio.com/s/koryhoang/kh-002-tactical-rotation-equities-reits-commodities-treasuri/v2",
claim="TIP>12月均线且13612W>0 时 7 资产 12 月动量 top4 等权，否则 SPY>SMA10 持 TLT 反之 UUP，周调",
relatives=["r427-caa-defensive","r364-defense-first","r104-adaptive-asset-allocation"], family="kh002-tip-gate", trials=4,
flaw="作者 4 天发 4 版（trials≥4）；作者自报同日成交、本版次日执行；2026-12 发布整窗样本内；周调换手 20.9 倍/年；独立复核 statsmodels 对上（alpha 7.20%/年、t2.96）",
death="", rescue="候选不抢救不调参，等新数据；t 离暂定线差 0.04",
stype="配置轮动", freq="周频", asset="多资产ETF"),
"r682": dict(title="SPY/VIX 门控做多 GBP/USD（QS Intermarket）",
source="blog", source_name="Quantified Strategies Intermarket",
url="https://quantifiedstrategies.substack.com/p/intermarket-trading-strategies-backtests",
claim="SPY<SMA21 且 VIX<40 持 GBP/USD，否则现金",
relatives=["r3-fx-monthend-fix"], family="qs-intermarket", trials=1,
flaw="现货价不含英美息差；QS 自报 315 笔胜率 66% 与本版方向相反，疑其时序/样本不同",
death="t-5.77，alpha -6.50%/年；信号方向在 2006-2026 全窗为负，无信号",
rescue="反号是事后钓鱼，放弃",
stype="宏观择时", freq="日频", asset="GBP/USD"),
"r683": dict(title="BTC/ETH 双趋势票（QQQ 趋势+自身趋势）",
source="github", source_name="open-familyoffice",
url="https://open-familyoffice.com/research/crypto-nasdaq-trend-two-votes/index.html",
claim="每币 25%×(QQQ>SMA200)+25%×(币>SMA200)，月调余现金",
relatives=["r278-btc-eth-leader-rotation","r670-btc-ema-vhf-4h"], family="crypto-trend-votes", trials=2, blocked=True,
flaw="Yahoo ETH 数据 2017-11 起，窗口 2018-06→2026-11 仅 101 月；作者自证 2022 后失效",
death="腿次 53<100 判 blocked；探索性 t1.20、留出 alpha -36.46%/年 t-1.89",
rescue="不为凑腿数改频率，放弃",
stype="动量/趋势", freq="月频", asset="BTC/ETH"),
"r684": dict(title="收益型指数 ETF 动量轮动 top2（PFF/CWB/AMLP/HYG/EMB/VNQ）",
source="other", source_name="各指数方法论 ETF 池（猎手组装）",
url="https://www.ice.com/publicdocs/fixed_income/indices/ICE_Preferred_Stock_Index.pdf",
claim="6 只收益型 ETF 月末 6 月收益 top2 等权",
relatives=["r666-pff-spy-hedged","r665-mna-spy-hedged","r629-cwb-spy-hedged"], family="income-etf-rotation", trials=1,
flaw="池子猎手事后挑、6 月回望猎手定，只测一版；AMLP 税务拖累不进回测；窗口 2011 起无 2008 熊市、熊市段仅 1 月",
death="t-1.16，alpha -1.91%/年，留出 t-1.97；收益资产内部动量无边",
rescue="无信号放弃",
stype="动量/趋势", freq="月频", asset="多资产ETF"),
"r685": dict(title="Connors 累计 RSI(2) 两日和<50 ETF 篮子（Y=50）",
source="book", source_name="Connors Short Term Trading Strategies That Work",
url="https://investpost.org/",
claim="16 ETF 槽位，收盘>SMA200 且 RSI2 两日和<50 入场，RSI2>65 出场",
relatives=["sweep-rsi2-connors","r430-connors-rsi4-spy"], family="connors-cumrsi", trials=2,
flaw="平均仓位低、现金拖累；次日收盘执行近似原文次日开盘",
death="t1.16，留出 alpha +0.10%/年 t0.06；入场定义换累计版仍无留出边",
rescue="Y=35 版 r685b",
stype="均值回归", freq="日频", asset="多资产ETF"),
"r685b": dict(title="Connors 累计 RSI(2) Y=35 抢救版",
source="book", source_name="Connors",
url="https://investpost.org/",
claim="r685 入场阈值改两日和<35",
relatives=["r685-connors-cumrsi2-basket"], family="connors-cumrsi", trials=2,
flaw="同 r685",
death="t1.33，留出 t0.32，10bps t0.46；阈值收紧不救留出段",
rescue="已是抢救版，家族关闭",
stype="均值回归", freq="日频", asset="多资产ETF"),
"r686": dict(title="Chan Kalman 滤波配对 EWC/EWA",
source="book", source_name="Chan Algorithmic Trading",
url="https://hft.guru/",
claim="Kalman 时变 β，预测误差 ±1√Q 入场、回 0 出场，美元中性",
relatives=["r128-ewa-ewc-pairs","r285-gld-gdx-johansen-pairs"], family="chan-kalman-pair", trials=2,
flaw="beta-only Kalman、截距 0、Ve=0.001 文献默认值；1228 次入场换手 111 倍/年",
death="t2.23 候选区但留出 alpha -2.58%/年 t-1.04，10bps t-0.68 死成本硬门",
rescue="冻结权重版 r686b",
stype="套利/配对", freq="日频", asset="EWC/EWA"),
"r686b": dict(title="Chan Kalman 冻结权重抢救版",
source="book", source_name="Chan Algorithmic Trading",
url="https://hft.guru/",
claim="入场定 β 权重、持有期不调仓",
relatives=["r686-chan-kalman-ewc-ewa"], family="chan-kalman-pair", trials=2,
flaw="同 r686；换手仍 111 倍/年——成本来自入场次数本身非权重漂移",
death="t2.25，留出 t-1.04，10bps t-0.65；信号频率与成本结构不相容",
rescue="已是抢救版，放弃",
stype="套利/配对", freq="日频", asset="EWC/EWA"),
"r687": dict(title="Raschke Anti 随机指标钩回 ETF 篮子",
source="book", source_name="Raschke Street Smarts",
url="https://trade-reign.com/",
claim="%D 连升3日趋势+%K 下钩上钩做多、镜像做空，持有 5 日，5 ETF 槽位",
relatives=["r500-raschke-holy-grail-sectors","r333-raschke-80-20-spy"], family="raschke-anti", trials=1,
flaw="5 日出场为改编非原版日内；%D 斜率定义可复现化处理",
death="t-1.68，alpha -2.66%/年；钩回信号日频版为负",
rescue="无信号放弃",
stype="动量/趋势", freq="日频", asset="多资产ETF"),
"r688": dict(title="Elder Force Index(2) 顺势抄底 SPY 多空对称",
source="book", source_name="Elder Trading for a Living",
url="https://archive.org/",
claim="收盘>EMA22 且 FI2 转负做多转正出，镜像做空",
relatives=["r655-elder-impulse-spy"], family="elder-fi", trials=1,
flaw="成交量口径漂移（只用符号）；换手 76 倍/年",
death="t-0.56，alpha -1.51%/年；量价振荡器零轴穿越无边且成本高",
rescue="放弃",
stype="均值回归", freq="日频", asset="SPY"),
"r689": dict(title="台湾 0056/0050 月频相对动量轮动（美元口径）",
source="other", source_name="台湾 ETF 相对动量（猎手组装）",
url="https://finance.yahoo.com/quote/0056.TW",
claim="月末 12 月收益高者全仓，美元换算",
relatives=["r287-cn-28-rotation"], family="taiwan-rotation", trials=1, blocked=True,
flaw="Yahoo 数据坏 tick 已清洗（0050 2014 拆股复权漏调、TWD=X 2011 坏价）；台股涨跌停/除息税不进模型",
death="腿次 61<100 判 blocked；探索性 t0.56、留出 t1.00",
rescue="不为凑腿数改回望，放弃",
stype="动量/趋势", freq="月频", asset="0056/0050.TW"),
"r691": dict(title="宏观公布日持有 SPY（FOMC∪CPI∪就业，Savor-Wilson）",
source="paper", source_name="Savor & Wilson 2013/2014",
url="https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2051225",
claim="公布日前一交易日收盘买 SPY、公布日收盘卖，其余现金",
relatives=["r18-fomc-drift","r67-spy-fomc-cycle-even-weeks","r497-fomc-week-anomaly-composite"], family="macro-announcement", trials=1,
flaw="日历数据 2010 起（BLS 经 ZipLime HF、FOMC 经 fed 官网）；进出换手 59 倍/年成本拖累约 3%/年；2020 紧急会议用声明日",
death="t-2.70，alpha -3.87%/年，留出 t-2.38；公布日溢价 2010 后衰减且被进出成本吃光，10bps t-4.75",
rescue="子集版是钓鱼，放弃",
stype="事件驱动", freq="日频", asset="SPY"),
}

SLUGS = {
"r424":"r424-momentum-based-balancing","r424b":"r424b-virag-winners-only",
"r424c":"r424c-virag-drop-one","r424d":"r424d-virag-model4-3m",
"r436":"r436-graham-index-cn","r614":"r614-ms-map-trend-qis","r614b":"r614b-map-trend-monthly",
"r615":"r615-jpm-etf-efficiente5-qis","r635":"r635-spy-gld-tlt-momentum-rotation",
"r673":"r673-qc-efficiency-ratio-rotation","r673b":"r673b-qc-efficiency-21d",
"r681":"r681-kh002-tip-gate-rotation","r682":"r682-spy-vix-gbp-gate",
"r683":"r683-btc-eth-two-votes","r684":"r684-income-etf-momentum-top2",
"r685":"r685-connors-cumrsi2-basket","r685b":"r685b-connors-cumrsi2-y35",
"r686":"r686-chan-kalman-ewc-ewa","r686b":"r686b-chan-kalman-frozen",
"r687":"r687-raschke-anti-basket","r688":"r688-elder-force-index2",
"r689":"r689-taiwan-0056-0050-rotation","r691":"r691-macro-announcement-days-spy",
}

BACKLOG = [
("r690-cn-convertible-index-rotation","中证转债 000832/沪深300 月频相对动量轮动",
"other","中证指数","https://www.csindex.com.cn/",
"月末 12 月收益高者全仓（指数点位口径）",
["r221-bigquant-double-low-convertibles","r629-cwb-spy-hedged"],"cn-cb-rotation",
f"{TODAY} 全猎场第十六轮新点子（muse）。状态：backlog——新浪 000832 序列截断 2012-09→2018-12，东财 push2 本机 IP 限流，数据门未过不硬测。亲戚 r221 双低个券面板、r629 CWB 对冲。缺陷：价格指数不含票息、指数不可直接交易（511380 2018 后）。同源亲戚 r695-csi-dividend-rotation（同为中证指数轮动，差在转债腿 vs 红利腿）。",
"动量/趋势","月频","中证转债/沪深300"),
("r692-semivariance-asymmetry-xs","好/坏半方差不对称截面多空（Bollerslev-Li-Zhao 日频改编）",
"paper","Bollerslev, Li & Zhao JFQA 2020","https://academic.oup.com/jfqa/article/55/1/293/5487267",
"S&P500 21 日上行半方差占比最低 1/5 多、最高 1/5 空，月调",
["r678-sp500-idiosyncratic-skewness","r582-sp500-realized-skewness-weekly"],"semivariance-xs",
f"{TODAY} 全猎场第十六轮新点子（muse，A/H 猎手 AH-2）。状态：backlog——需时点成分面板（本机无 Claude r676-r680 管线缓存），当前成分版幸存者偏差未定口径，排队。原文周频+日内数据，本版月频+日收益改编须明标。",
"截面因子","月频","S&P 500截面"),
("r693-crypto-upside-idiovar-reversal","Crypto 上行特质方差反转截面（Pan & Zhai SSRN 7783478）",
"paper","Pan & Zhai SSRN 7783478","https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7783478",
"Binance 永续周频：上行特质半方差占比最高 1/5 空、最低 1/5 多，funding 逐日结算计成本",
["r12-ivol"],"crypto-idiovar",
f"{TODAY} 全猎场第十六轮新点子（muse，A/H 猎手 AH-3）。状态：backlog——data.binance.vision 期货归档（永续日K+fundingRate）实测可达（新口子，旧记 451 是实时接口），但时点在市宇宙枚举+退市保留+funding 结算工程未做，排队。",
"截面因子","周频","crypto永续"),
("r694-ipo-lockup-expiry-short","IPO 锁定期到期做空篮子（Field & Hanka）",
"paper","Field & Hanka JF 2001","https://papers.ssrn.com/sol3/papers.cfm?abstract_id=226564",
"到期前 5 日等权做空 IPO 篮子、T+1 回补，SPY 对冲",
["r671-sp500-addition-window","r672-buyback-announcement-drift"],"ipo-lockup",
f"{TODAY} 全猎场第十六轮新点子（muse，A/H 猎手 AH-4）。状态：backlog——招股书锁定期解析工程（与 r671/r672 共用 EDGAR 事件管线排队）；新股借券费无免费历史、>5%/年剔除口径未定。",
"事件驱动","日频","美股IPO"),
("r695-csi-dividend-rotation","中证红利 000922/沪深300 月频相对动量轮动",
"other","中证指数","https://www.csindex.com.cn/",
"月末 12 月收益高者全仓",
["r436-graham-index-cn"],"cn-dividend-rotation",
f"{TODAY} 全猎场第十六轮新点子（muse，F 猎手 F-3）。状态：backlog——新浪 000922 截断至 2019-01，且价格指数不含约 4-5%/年股息，拿到全收益 H00922 免费序列前不硬测。同源亲戚 r690-cn-convertible-index-rotation（同为中证指数轮动，差在红利腿 vs 转债腿）。",
"动量/趋势","月频","中证红利/沪深300"),
]
for rid, meta in M.items():
    o = res(rid)
    trades = int(o.get("legs", 0))
    meta = dict(meta)
    meta["trades"] = trades
    slug = SLUGS[rid]
    tier = o["tier"]
    if meta.get("blocked"):
        status, verdict = "backlog", "blocked"
    elif tier == "candidate":
        status, verdict = "candidate", "candidate"
    elif tier == "provisional":
        status, verdict = "provisional", "provisional"
    elif tier == "win":
        status, verdict = "published", "win"
    else:
        status, verdict = "killed", "fail"
    entry = by_id.get(slug)
    is_new = entry is None
    if is_new:
        entry = {"id": slug, "kind": "strategy", "aliases": [],
                 "date_added": TODAY, "priority": None, "tags": [],
                 "note_url": None, "deployment": None, "trade_role": None}
        ideas.append(entry)
        by_id[slug] = entry
    entry.update({
        "title": meta["title"], "source": meta["source"],
        "source_name": meta["source_name"], "source_url": meta["url"],
        "updated_by": "muse", "status": status, "verdict": verdict,
        "claim": meta["claim"], "baseline": "SPY buy-hold",
        "result": result_block(o, trades),
        "notes": notes_text(rid, o, meta),
        "ready_to_trade": ("低（候选，未过门，不给交易建议）" if tier == "candidate"
                           else "🔴 不建议：未过门"),
        "key_flaw": meta["flaw"], "gate_version": "v2026-12-09",
        "family": meta["family"], "relatives": meta["relatives"],
        "trials": meta["trials"], "date_updated": TODAY,
        "strategy_type": meta["stype"], "frequency": meta["freq"], "asset": meta["asset"],
    })
    if meta.get("death"):
        entry["result"]["kill_reason"] = meta["death"]
    print(rid, slug, status, verdict, "t", round(o["full"]["t_gate"], 2), "legs", trades,
          "new" if is_new else "upd")

for slug, title, source, sname, url, claim, relatives, family, notes, stype, freq, asset in BACKLOG:
    if slug in by_id:
        continue
    e = {"id": slug, "title": title, "kind": "strategy", "source": source, "source_name": sname,
         "source_url": url, "aliases": [], "date_added": TODAY, "updated_by": "muse",
         "status": "backlog", "verdict": "blocked", "claim": claim, "baseline": "SPY buy-hold",
         "result": None, "priority": None, "tags": [], "note_url": None, "notes": notes,
         "ready_to_trade": "🔴 不建议：未测", "trade_role": None,
         "key_flaw": "数据/工程门未过", "gate_version": "v2026-12-09", "family": family,
         "relatives": relatives, "trials": 0, "deployment": None, "date_updated": TODAY,
         "strategy_type": stype, "frequency": freq, "asset": asset}
    ideas.append(e)
    by_id[slug] = e
    print("backlog", slug)

cat["updated"] = TODAY
with open("catalog_new.json", "w") as f:
    json.dump(cat, f, ensure_ascii=False, indent=1)
    f.write("\n")
print("total", len(ideas))
import collections
print(collections.Counter((i.get("status"), i.get("verdict")) for i in ideas))
