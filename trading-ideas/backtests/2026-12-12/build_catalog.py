"""Build catalog_new.json from live catalog.json + this round's results.
51 tested (r213/r214 updates + r235-r283 new) + 10 backlog (r284-r293)."""
import json, glob, os

HERE = os.path.dirname(os.path.abspath(__file__))
KF_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html"
AQR_URL = "https://www.aqr.com/Insights/Datasets"

# id -> (title, source, source_name, source_url, claim, family, relatives, flaw, rescue)
META = {
"r213-qs-calendar-rotation": None, # update existing
"r214-haa-gated-triplet": None,
"r235-uso-tlt-position-timing": ("USO 位置择时 TLT 多空（notfinancial）","blog","notfinancial Substack〈Crude Awakening〉","https://notfinancial.substack.com/p/crude-awakening-using-uso-to-time","TLT 与 USO 同在各自均线下做多 TLT、同在上方做空 TLT、不一致保持。","oil-bond-timing",["r190-wti-bno-uso-spread","r4-crude-inventory-surprise"],"参数 14/30 作者选定；空头腿逆长期债牛。","抢救 r279（只多/现金版）已测，仍 killed，家族放弃。"),
"r236-msft-dip-buy-ibs-atr": ("MSFT 回调买入 IBS+ATR 深度门（EmpiricaLab）","blog","EmpiricaLab EL-R-2026-334","https://empiricalab.substack.com/p/microsoft-pullback-rule","MSFT 收盘低于 10 日高−1×ATR(25) 且 IBS<0.3 买入，收盘破前高卖出。","ibs-dip",["r196-quant100-033-ibs-spy","r238-snapback-gradea-ibs-spy"],"单票事后选（MSFT 幸存赢家）；换手极高，10bps 档降为候选。","暂定不救；升 win 只能靠更长窗口，不调参。"),
"r237-tech-top2-weekly-momentum": ("六只科技龙头 Top-2 周频轮动（Masterful Capital）","blog","Masterful Capital quant 页","https://www.masterfulcapital.com/quant.html","META/AMZN/GOOGL/TSLA/NVDA/MU 周五按 6 月动量排名、200 日线上前 2 各 50%。","tech-leaders-momentum",["r206-alphapilot-tech-leaders-short-nasdaq"],"6 只池子 2026 年事后挑赢家（一阶缺陷）；窗口 2016 起无 2008 熊市；最大回撤深于 SPY。","暂定不救；池子选择偏差无法靠改规则修复。"),
"r238-snapback-gradea-ibs-spy": ("Snapback Grade-A IBS 上升趋势回撤 SPY（AlgoNexta）","community","TradingView AlgoNexta〈Snapback IBS〉","https://www.tradingview.com/script/zYIviiA6-Snapback-IBS-Mean-Reversion-Strategy-in-an-Uptrend-AlgoNexta/","SPY IBS<0.2+200 日线上+深度回撤带入场，1% 风险仓位，1R 平半。","ibs-dip",["r196-quant100-033-ibs-spy","r236-msft-dip-buy-ibs-atr"],"1% 风险仓位使 alpha 相对 SPY 太小。","抢救 r280（全仓版）已测，仍 killed，家族放弃。"),
"r272-connors-double-7s-spy": ("Connors Double 7s SPY（书）","book","Connors & Alvarez《Short Term Trading Strategies That Work》","https://ripbacktest.com/posts/double-7s-strategy-spy/","SPY 200 日线上且收盘为 7 日最低买入，7 日最高卖出。","connors-short-term",["sweep-rsi2-connors","r86-sp500-stock-rsi2-dip"],"在场率约 30%，暴露不足与 RSI2 亲戚同源。","放弃：暴露不足是结构性的，加暴露等于换策略（收敛到 RSI2 家族已杀）。"),
"r273-vix9d-vix-contango-spy": ("VIX9D/VIX 前端 contango 择时 SPY（改编版）","blog","Finetiq/Clement VIX term structure regime","https://ideas.finetiqsystems.com/en/ideas/vix-term-structure-regime/","VIX9D<VIX 持 SPY，否则现金（原文 VIX/VIX3M 两日确认版切换<100，改前端单日版并注明）。","vix-term-timing",["p1-vix-term-structure","r14-vol-edge","r8-vix-tier"],"切换 582 次成本拖累大；窗口 2011 起无 2008。","放弃：信号本身 alpha 约 0，降频改法收敛到原文版且交易数<100。"),
"r274-skew140-timing-spy": ("SKEW<140 水平择时 SPY","blog","Summa Money SKEW 经验法则","https://summamoney.com/investing/the-burst/secret-indicator-forecasts-market-plunge/","SKEW<140 持 SPY，≥140 持现金。","skew-timing",["r80-skew-dispersion-timing","r127-fomc-skew-tail"],"作者侧负面证据已注明（>131 对未来收益无信息），照测证伪。","放弃：alpha 为负，无信号可救。"),
"r275-kama-cross-spy": ("Kaufman KAMA(10/2/30) 交叉 SPY（书）","book","Kaufman《Smarter Trading》KAMA","https://ideas.finetiqsystems.com/en/ideas/kama-trend/","收盘上穿 KAMA 持 SPY，下穿持现金。","adaptive-ma-timing",["sweep-golden-cross"],"切换 800 次 whipsaw 成本吃掉全部收益。","放弃：成本结构性死亡，加过滤收敛到已杀均线择时家族。"),
"r276-vvix-vix-ratio-spy": ("VVIX/VIX<6 择时 SPY（翻译版）","blog","LayQuant VIX 期权甜点区","https://layquant.substack.com/p/trading-options-on-the-vix-index","VVIX/VIX<6 持 SPY 否则现金（原文交易 VIX 期权，翻译成股票开关并注明）。","vix-ratio-timing",["r2-vix-premium","r112-spy-vrp-timing"],"改编成分最重；beta 0.92 近乎持有。","放弃：alpha 为负，翻译版无信号。"),
"r277-wiki-attention-btc-ls": ("Wikipedia 注意力 BTC 日频多空（ElBahrawy 2019）","paper","ElBahrawy et al. 2019 Frontiers in Blockchain","https://www.frontiersin.org/journals/blockchain/articles/10.3389/fbloc.2019.00012/pdf","Bitcoin 词条浏览量上升次日做空 BTC、下降做多，每日翻仓。","wiki-attention",["r72-wiki-attention-timing","r3-attention-reversal"],"翻仓成本拖累约 260%/年换手口径；单币版（原文 17 币篮子名单未取到）。","放弃：毛信号亦弱、成本结构性死亡，降频收敛到已杀 r72。"),
"r278-btc-eth-leader-rotation": ("BTC/ETH 领导者轮动（AlphaPilot，多/现金改编版）","blog","AlphaPilot playbook BTC/ETH rotation","https://www.alphapilot.tech/playbooks/btc-eth-rotation-with-a-trend-filter-274-backtest-983773","20 日动量 leader（2pp 迟滞带）在 50 日线上方持有，否则现金（原文空 laggard 腿因永续资金费数据不在手而去掉并注明）。","crypto-leader-rotation",["r206-alphapilot-tech-leaders-short-nasdaq","r205-alphapilot-vol-target-qqq-brk-schd"],"最大回撤 −67%；窗口 2017 起；改编版非原文。","暂定不救；补空头腿须永续资金费全历史，记 backlog 线索。"),
"r279-uso-tlt-longonly-rescue": ("USO/TLT 只多版（r235 抢救）","blog","notfinancial Substack（r235 抢救变体）","https://notfinancial.substack.com/p/crude-awakening-using-uso-to-time","同 r235 信号，只多/现金，不做空 TLT。","oil-bond-timing",["r235-uso-tlt-position-timing"],"10bps 档留出段 t<1。","放弃：抢救版仍死在 10bps 硬门，家族关闭。"),
"r280-snapback-fullnotional-rescue": ("Snapback 全仓版（r238 抢救）","community","TradingView AlgoNexta（r238 抢救变体）","https://www.tradingview.com/script/zYIviiA6-Snapback-IBS-Mean-Reversion-Strategy-in-an-Uptrend-AlgoNexta/","同 r238 信号与出场，100% 名义仓位（偏离原文 1% 风险 sizing 并注明）。","ibs-dip",["r238-snapback-gradea-ibs-spy","r236-msft-dip-buy-ibs-atr"],"全仓后 t 仍 <2，信号本身不够。","放弃：抢救版仍 killed，Snapback 家族关闭。"),
"r281-aqr-qmj-us": ("AQR QMJ 美国质量因子单腿（官方序列）","paper","AQR Data Library QMJ Factors Monthly","https://www.aqr.com/Insights/Datasets","多高质量空低质量月频多空，AQR 官方序列 100% 名义。","aqr-qmj",["r2-qmj-multifactor","r282-aqr-qmj-global"],"留出段 Sharpe 接近 0；10bps 档留出段 t<1。","放弃：死在成本压力硬门，换质量定义等于新因子。"),
"r282-aqr-qmj-global": ("AQR QMJ 全球质量因子单腿（官方序列）","paper","AQR Data Library QMJ Factors Monthly","https://www.aqr.com/Insights/Datasets","全球多高质量空低质量月频多空，AQR 官方序列。","aqr-qmj",["r2-qmj-multifactor","r281-aqr-qmj-us"],"全窗口 t 过门但 10bps 档留出段 Sharpe≤0 死在硬门；Sharpe 远低于 SPY。","放弃：成本压力下留出段塌，机制性近 miss 不调参救。"),
"r283-aqr-hml-devil-us": ("AQR HML Devil 美国价值因子（官方序列）","paper","AQR Data Library HML Devil","https://www.aqr.com/Insights/Datasets","现价 B/M 多高空低月频多空，AQR 官方序列。","aqr-hml-devil",["r19-value-hml"],"筛选段价值因子长期为负。","放弃：历史本身弱，换价值定义是另一因子。"),
}
REG_CN = {"developed":"发达市场","developed-ex-us":"发达除美国","europe":"欧洲","japan":"日本",
"asiapac-ex-japan":"亚太除日本","north-america":"北美","emerging":"新兴市场"}
FAC_CN = {"smb":"SMB 规模","hml":"HML 价值","rmw":"RMW 盈利","cma":"CMA 投资","wml":"WML 动量"}

def fmt_pct(x, dec=1): return f"{x*100:+.{dec}f}%"
def notes_for(eid, o, meta):
    f, h, seg = o["full"], o["holdout"], o["segments"]
    tier = o["tier"]; cs = o["cost_sensitivity"]
    head = {"provisional":"","candidate":"","killed":""}[tier]
    lines = [f"{head}{o['reason']}。标签「{o['label']}」。"
    f"全窗口 alpha 年化 {fmt_pct(f['alpha_annual'],2)}、t_ols {f['t_ols']:.2f} / t_nw {f['t_nw']:.2f}（门 3.69）、beta {f['beta']:.2f}、相关 {f.get('corr',float('nan')):.2f}；"
    f"留出段 alpha 年化 {fmt_pct(h['alpha_annual'],2)}、t={h['t_gate']:.2f}、Sharpe {seg['holdout']['sharpe']:.2f}；"
    f"10bps 档 {cs['10']['tier']}（t={cs['10']['t_gate']:.2f}、留出段 t={cs['10']['holdout_t']:.2f}），20bps 档 {cs['20']['tier']}（t={cs['20']['t_gate']:.2f}，降级标注）。"]
    if meta: lines.append(meta)
    lines.append("分段 Sharpe（rf=0）：筛选段 %.2f 对 SPY %.2f；留出段 %.2f 对 %.2f；熊市段 %.2f 对 %.2f；非熊市段 %.2f 对 %.2f；全窗口 %.2f 对 %.2f。"
    % (seg['screen']['sharpe'],seg['screen']['spy_sharpe'],seg['holdout']['sharpe'],seg['holdout']['spy_sharpe'],
    seg['bear']['sharpe'],seg['bear']['spy_sharpe'],seg['non_bear']['sharpe'],seg['non_bear']['spy_sharpe'],
    seg['full']['sharpe'],seg['full']['spy_sharpe']))
    lines.append("累计（累计收益）%s 对 SPY %s，年化 %s 对 %s，最大回撤 %.1f%% 对 SPY %.1f%%。换手 %.1f/年、成本拖累 %.0fbp/年。FF6 alpha 年化 %s、t=%.2f，factor_tilt=%s。RF 补值 %d 期（%s）。"
    % (fmt_pct(o['cumulative']['strategy_total']), fmt_pct(o['cumulative']['spy_total']),
    fmt_pct(o['annualized']['strategy'],2), fmt_pct(o['annualized']['spy'],2),
    o['max_drawdown']['strategy']*100, o['max_drawdown']['spy']*100,
    o.get('turnover_per_year') or 0, o.get('cost_drag_bps_per_year') or 0,
    fmt_pct(o['ff']['ff_alpha_ann'],2) if o.get('ff') and 'ff_alpha_ann' in o['ff'] else 'NA',
    o['ff']['ff_alpha_t'] if o.get('ff') and 'ff_alpha_t' in o['ff'] else float('nan'),
    str(o.get('factor_tilt')).lower(), o.get('rf_periods_filled',0), o.get('rf_source')))
    return "\n\n".join(lines)

def result_block(o, trades):
    seg = {k: ({"n":v["n"],"sharpe":round(v["sharpe"],3),"spy_sharpe":round(v["spy_sharpe"],3),"gate":round(v["spy_sharpe"],3)}
    if isinstance(v,dict) and "sharpe" in v else v) for k,v in o["segments"].items()}
    return {"sample": f"{o['window']['start']}->{o['window']['end']}",
    "sharpe": round(o["segments"]["full"]["sharpe"],3),
    "baseline_sharpe": round(o["segments"]["full"]["spy_sharpe"],3),
    "strategy": fmt_pct(o["cumulative"]["strategy_total"],2),
    "baseline": fmt_pct(o["cumulative"]["spy_total"],2),
    "excess_pp": round((o["cumulative"]["strategy_total"]-o["cumulative"]["spy_total"])*100,2),
    "excess_ann_pp": round((o["annualized"]["strategy"]-o["annualized"]["spy"])*100,2),
    "max_dd": f"{o['max_drawdown']['strategy']*100:.2f}%",
    "trades": trades, "segments": seg,
    "alpha_t": round(o["full"]["t_gate"],2), "alpha_ols": round(o["full"]["t_ols"],2),
    "alpha_nw": round(o["full"]["t_nw"],2), "alpha_ann": round(o["full"]["alpha_annual"]*100,2),
    "holdout_t": round(o["holdout"]["t_gate"],2),
    "holdout_sharpe": round(o["segments"]["holdout"]["sharpe"],3),
    "holdout_alpha_ann": round(o["holdout"]["alpha_annual"]*100,2),
    "dsr": None, "spa_p": None, "pbo": None,
    "ff_alpha_ann": round(o["ff"]["ff_alpha_ann"],4) if o.get("ff") and "ff_alpha_ann" in o["ff"] else None,
    "ff_alpha_t": round(o["ff"]["ff_alpha_t"],2) if o.get("ff") and "ff_alpha_t" in o["ff"] else None,
    "factor_tilt": o.get("factor_tilt"),
    "cost_stress_tier": o["cost_sensitivity"]["10"]["tier"],
    "turnover_per_year": round(o["turnover_per_year"],2) if o.get("turnover_per_year") else None,
    "cost_drag_bps_per_year": round(o["cost_drag_bps_per_year"],1) if o.get("cost_drag_bps_per_year") else None,
    "gate_tier": o["tier"], "label": o["label"]}

def main():
    cat = json.load(open(os.path.join(HERE,"catalog.json")))
    ideas = cat["ideas"]; by_id = {x["id"]: x for x in ideas}
    results = {}
    for f in glob.glob(os.path.join(HERE,"results_r*.json")):
        o = json.load(open(f)); results[o["meta"]["id"]] = o
    # KF meta generation
    for eid, o in results.items():
        if eid.startswith("r2") and "-kf-" in eid and eid not in META:
            parts = eid.split("-kf-")[1].rsplit("-",1)
            reg, fac = parts[0], parts[1]
            META[eid] = (f"Ken French {REG_CN[reg]} {FAC_CN[fac]}因子（官方序列，月频多空）","paper",
            "Ken French Data Library 区域因子","https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html",
            f"{REG_CN[reg]}股票 {FAC_CN[fac]} 多空月频持有，KF 官方发布序列 100% 名义。",
            "kf-regional-factors",
            ["r199-emerging-wml","r200-emerging-hml"],
            "官方因子序列非自建信号；多空腿真实借券与冲击未计（只扣 0.5%/年下限）。",
            "放弃：换区域/因子定义即同批另一格，已全测；不单独抢救。")
    extra_notes = {
    "r213-qs-calendar-rotation": "2026-12-12 实测（muse，全猎场第九轮，类别 B；原 backlog r213）。亲戚：r227-country-sector-seasonality（claude 季节性截面版 killed）——本条是三资产日历轮动。规则：1-3 月 GLD、4 月 SPY、5-9 月 TLT、10-12 月 SPY，月末收盘切换（作者开盘执行，披露差异）。窗口 2006-01-03→2026-11-30 日频 5260 天，80/20，167 腿。缺陷：切换月份是作者在 1980-2026 全样本上挑的，整窗对规则选择都是样本内；留出段 alpha 塌到接近 0 即季节性衰减/事后挑选的证据。抢救：放弃——改月份等于重新挑参数，收敛到季节性家族已杀条目。代码 backtests/2026-12-12/。",
    "r214-haa-gated-triplet": "2026-12-12 实测（muse，全猎场第九轮，类别 B；原 backlog r214，下轮优先条）。亲戚：r17-haa（killed，父母一）、r18-triplet（killed，父母二）、r195-haa-simple-upgrade（候选，同作者升级版）——本条是 Triplet 选股 + HAA TIP 金丝雀的组合。规则对策略页逐项核对：TIP 1/3/6/12 月收益和≤0 时持 IEF/BIL 较好者（59/222 月关仓）；否则 10 资产按 3/6/12 月均值动量胜 BIL 者取前 5、最低相关三元组各 1/3。窗口 2008-06→2026-11 共 222 月，70/30，375 腿。独立复核 recheck_r214.py（全新脚本、statsmodels OLS+HAC、独立拉 Yahoo）：alpha 年化 +7.22%、t_ols 3.59/t_nw 4.13、留出段 t 2.15，与主回测（+7.32%、t 3.63、留出段 t 2.11）接近，差为日聚合 vs 月近似口径。暂定不算 win、不写研读笔记页、不给交易建议；离门差 0.06，升 win 只能靠更长窗口/新数据，不可调参。代码 backtests/2026-12-12/。",
    }
    for eid, o in sorted(results.items()):
        trades = o["meta"].get("trades_legs") or o["meta"].get("trades") or 0
        if eid in ("r213-qs-calendar-rotation","r214-haa-gated-triplet"):
            x = by_id[eid]
            x["status"] = o["tier"] if o["tier"]!= "killed" else "killed"
            x["verdict"] = o["tier"] if o["tier"]!= "killed" else "fail"
            x["result"] = result_block(o, trades)
            x["notes"] = notes_for(eid, o, extra_notes[eid])
            x["updated_by"] = "muse"; x["date_updated"] = "2026-12-12"
            x["gate_version"] = "v2026-12-09"
            if o["tier"] == "provisional":
                x["ready_to_trade"] = "低（暂定，未过 Bonferroni 门，不给交易建议）"
            continue
        title, source, sname, surl, claim, family, relatives, flaw, rescue = META[eid]
        meta_note = (f"2026-12-12 新点子实测（muse，全猎场第九轮）。亲戚：{'、'.join(relatives)}（区别见预注册 PRE_REGISTER_batch1/3 或 kf_regional）。"
        f"窗口 {o['window']['start']}→{o['window']['end']}，{o['window']['n_periods']} 期，分割点 {o['window']['split_date']}，{trades} 腿。缺陷：{flaw} 抢救/放弃：{rescue} 代码 backtests/2026-12-12/。")
        if eid.startswith(("r281","r282","r283")):
            meta_note += " 同源 AQR 数据集亲戚：r281-aqr-qmj-us、r282-aqr-qmj-global、r283-aqr-hml-devil-us、r291-aqr-vme-factors（backlog）——同为 AQR 官方序列但因子不同（质量美国/质量全球/价值 Devil/跨资产复合）。"
        if "-kf-" in eid:
            meta_note = (f"2026-12-12 新点子实测（muse，全猎场第九轮，类别 A；KF 区域因子整批 33 条同测，family kf-regional-factors 加 r199/r200 共 35 条试验账本，不按结果挑选）。"
            f"亲戚：r199-emerging-wml（暂定）、r200-emerging-hml（killed）——同管线不同区域/因子。输入为 KF 官方发布序列非自建；窗口 2006-01→2026-10 共 250 月，70/30，零成本多空 self_financing，成本双腿 10bp/月+借券 0.5%/年。缺陷：{flaw} 抢救/放弃：{rescue} 代码 backtests/2026-12-12/。")
        entry = {"id": eid, "title": title, "kind": "strategy", "source": source,
        "source_name": sname, "source_url": surl, "aliases": [],
        "date_added": "2026-12-12", "updated_by": "muse",
        "status": o["tier"] if o["tier"]!= "killed" else "killed",
        "verdict": o["tier"] if o["tier"]!= "killed" else "fail",
        "claim": claim, "baseline": "SPY buy-hold",
        "result": result_block(o, trades), "priority": None,
        "tags": [family], "note_url": None,
        "notes": notes_for(eid, o, meta_note),
        "ready_to_trade": ("低（暂定，未过 Bonferroni 门，不给交易建议）" if o["tier"]=="provisional"
        else "低（候选，不给交易建议）" if o["tier"]=="candidate" else None),
        "trade_role": None, "key_flaw": flaw, "gate_version": "v2026-12-09",
        "family": family, "relatives": relatives,
        "trials": 35 if "-kf-" in eid else 1,
        "deployment": None, "date_updated": "2026-12-12"}
        ideas.append(entry)
    backlog = [
    ("r284-sue-earnings-surprise","SUE 标准化盈余惊喜（151 Strategies #1）","community","QuantConnect 论坛 SUE 复现","https://www.quantconnect.com/forum/discussion/20418/151-1-standardized-unexpected-earnings-sue-from-151-trading-strategies-to-18-year-backtest-reality/","SUE=(本季 EPS−4 季前)/8 季差值 std，按 SUE 选股。","pead",["r131-earningsstreak","r208-pareto-earnings-growth-buy"],"backlog——EDGAR companyfacts EPS 面板+时点成分工程重，退市股缺口同 r19；帖内组合构造须先抠全。"),
    ("r285-gld-gdx-johansen-pairs","Chan GLD/GDX Johansen 协整配对（书）","book","Chan《Algorithmic Trading》第 4 章 / QuantRocket 复刻","https://www.quantrocket.com/blog/pairs-trading-still-viable","Johansen 对冲比价差布林带 20 日 ±1σ 多空。","pairs-cointegration",["r15-gatev-pairs","r128-ewa-ewc-pairs"],"backlog——Johansen 回看窗原文未写，预注册定死 trailing 252 日后测；逐日拟合工程量大。"),
    ("r286-rsrs-csi500-timing","RSRS 择时中证500（光大证券）","paper","光大证券 RSRS 系列研报","https://www.quantide.cn/en/posts/papers/rsrs%E6%8B%A9%E6%97%B6%E6%8C%87%E6%A0%87/","18 日高低回归斜率 600 日 z，±0.7 滞回开关。","cn-index-timing",["r71-cn-size-ls"],"backlog——数据靠 akshare 新浪管线（r71 已证），本轮未装 akshare 主环境；先数切换次数。"),
    ("r287-cn-28-rotation","二八轮动沪深300/中证500 周频","community","GitHub asmcos/quantrader 二八例子","https://github.com/asmcos/quantrader","每周持有过去 4 周涨幅高者。","cn-index-timing",["r71-cn-size-ls","r9-iwm-spy-relmom"],"backlog——同 r286 数据管线；先数切换次数。"),
    ("r288-garch-vol-target-spy","GARCH 波动率目标 SPY（hmaquant）","blog","hmaquant 216 Quant Books Ep.12","https://hmaquant.substack.com/p/216-quant-books-episode-12-volatility","月末扩展窗 GARCH(1,1)，仓位=15%/预测波动上限 150%，差>10pp 调仓。","vol-target",["r110-vol-target-60-40","r21-trend-vol-target"],"backlog——调仓数未报有 <100 风险；GARCH 拟合器/初值须预注册写死。"),
    ("r289-q5-factors","Hou-Xue-Zhang q5 因子 R_ROE/R_IA/R_EG/R_ME","paper","global-q.org q-factor 数据","https://global-q.org","三重排序官方因子序列月频多空。","q-factors",["r18-gpa-long"],"backlog——先核 CSV 末行日期（2023 版止于 2022-12，留出段陈旧须明说）。"),
    ("r290-jkp-theme-factors","JKP 13 主题因子（USA/Global）","paper","jkpfactors.com 预计算因子","https://jkpfactors.com/release-notes","Jensen-Kelly-Pedersen 13 主题月频多空序列。","jkp-factors",["r76-smileslope","r129-shortinterest"],"backlog——只测主题层 13 条，trials 记 153 因子背景；先核各主题首末行。"),
    ("r291-aqr-vme-factors","AQR Value/Momentum Everywhere 跨资产复合因子","paper","AQR VME 数据集","https://www.aqr.com/Insights/Datasets","8 类资产价值/动量多空等权复合月频。","aqr-vme",["r10-fx-carry-g10","r24-country-momentum"],"backlog——下载链接与末行待核；单资产版已测、复合版未测。同源亲戚 r281-aqr-qmj-us、r282-aqr-qmj-global、r283-aqr-hml-devil-us（同 AQR 数据集、因子不同）。"),
    ("r292-cn-commodity-tsmom-1m","中国商品期货 TSMOM 1 个月多空篮子","paper","Yang, Göncü & Pantelous 2018","https://ideas.repec.org/a/eee/finana/v60y2018icp177-196.html","月末过去 1 月收益符号多空约 20 品种等名义。","cn-commodity-tsmom",["r18-commodity-tsmom","r19-commodity-carry"],"backlog——新浪主力连续未复权换月跳空须处理，批量拉取须摊平。"),
    ("r293-eia-natgas-storage-ung","EIA 天然气库存季节偏离→UNG 周频","blog","thetrading.tools gas storage","https://www.thetrading.tools/gas-storage","库存低于 5 年同期均值多 UNG、高于空 UNG，周频。","eia-inventory",["r4-crude-inventory-surprise"],"backlog/blocked——EIA WNGSR 历史直连本轮未通，打通再测。"),
    ]
    for eid,title,source,sname,surl,claim,family,relatives,note in backlog:
        ideas.append({"id":eid,"title":title,"kind":"strategy","source":source,"source_name":sname,
        "source_url":surl,"aliases":[],"date_added":"2026-12-12","updated_by":"muse",
        "status":"backlog","verdict":"blocked" if "blocked" in note else None,
        "claim":claim,"baseline":"SPY buy-hold","result":None,"priority":None,
        "tags":[family],"note_url":None,
        "notes":f"2026-12-12 新点子（muse，全猎场第九轮）。状态：{note} 亲戚：{'、'.join(relatives)}。",
        "ready_to_trade":None,"trade_role":None,"key_flaw":None,"gate_version":"v2026-12-09",
        "family":family,"relatives":relatives,"trials":None,"deployment":None,"date_updated":"2026-12-12"})
    cat["updated"] = "2026-12-12"
    with open(os.path.join(HERE,"catalog_new.json"),"w") as f:
        json.dump(cat, f, indent=1, ensure_ascii=False); f.write("\n")
    print("total", len(ideas), "tested", len(results), "backlog added", len(backlog))

if __name__ == "__main__":
    main()
