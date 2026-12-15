"""Build catalog_new.json 2026-12-15."""
import glob, importlib.util, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("prev_build", os.path.join(HERE, "..", "2026-12-12-daily-digging", "build_catalog.py"))
prev = importlib.util.module_from_spec(spec); spec.loader.exec_module(prev)
_notes_for, result_block = prev.notes_for, prev.result_block
def notes_for(eid, o, meta):
    if o.get("tier") == "blocked":
        o2 = dict(o); o2["tier"] = "killed"
        return _notes_for(eid, o2, meta)
    return _notes_for(eid, o, meta)
DATE = "2026-12-15"; CODE = "代码 backtests/2026-12-15/。"
spec_rows = {}
for line in open(os.path.join(HERE, "_work", "quant100_SPEC.md")):
    m = re.match(r"\| (\d{3}) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|", line)
    if m:
        spec_rows["q" + m.group(1)] = (m.group(2).strip(), m.group(3).strip(), m.group(4).strip())
ORDER = "q050 q043 q045 q087 q069 q061 q040 q093 q099 q030 q028 q024 q029 q046 q054 q056 q032 q035 q038 q039 q063 q076 q081 q004 q008 q009 q010 q005 q006 q016 q018 q019 q020 q049 q055 q071 q072 q073 q074 q077 q078 q079 q080 q082 q083 q084 q086 q088 q094 q096 q097 q100".split()
assert len(ORDER) == 52
ids = {}; n = 444
for q in ORDER:
    ids[q] = "r%d-quant100-%s-%s" % (n, q[1:], spec_rows[q][0].replace("_", "-")); n += 1
for key, slug in [("ah1","correlation-neglect-industry"),("ah2","fomc-week-anomaly-composite"),("rssb","rssb-100-100-stacked"),("cooper180","cooper-180s-spy"),("holygrail","raschke-holy-grail-sectors"),("q069b","quant100-069b-tlt-month-end-extended"),("q099b","quant100-099b-gtaa-vol-target"),("q045b","quant100-045b-vol-regime-monthly"),("gsmom","gs-momentum-builder-qis")]:
    ids[key] = "r%d-%s" % (n, slug); n += 1
json.dump(ids, open(os.path.join(HERE, "id_map.json"), "w"), indent=1)
FLAW_Q = "quant-100 作者已试 100 行、本条为整批未测行补测（非看结果挑行）；Yahoo adjclose 代理，ETF 借券只扣 0.5%/年下限；窗口顶格 2006 起与作者 2008 起不同。"
def rescue_text(q, o):
    if o["tier"] == "candidate":
        return "候选不救援不调参；升档只能靠新数据/更长窗口，不算 win、不写研读笔记页、不给交易建议。"
    if o["tier"] == "blocked":
        return "放弃救援：交易数<100 是结构性的，改参数凑交易数即调参。"
    if q in ("q069", "q099", "q045"):
        return "抢救 %s 已测仍 killed，家族放弃。" % ids[q + "b"]
    return "放弃：全窗口/留出段信号不够强，改参数即调参且收敛到已杀同族（趋势/动量/均值回归/波动择时整批已多条 killed）。"
def entry(eid, title, source, sname, url, claim, family, relatives, flaw, trials, o, notes):
    status = o["tier"] if o else "backlog"
    if status == "blocked":
        status = "backlog"
    verdict = {"killed":"fail","candidate":"candidate","provisional":"provisional","blocked":"blocked"}[o["tier"]] if o else "blocked"
    return {"id":eid,"title":title,"kind":"strategy","source":source,"source_name":sname,"source_url":url,"aliases":[],"date_added":DATE,"updated_by":"muse","status":status,"verdict":verdict,"claim":claim,"baseline":"SPY buy-hold","result":result_block(o, o.get("trades_legs",0)) if o else None,"priority":None,"tags":[family],"note_url":None,"notes":notes,"ready_to_trade":"低（候选，未过门，不给交易建议）" if o and o["tier"]=="candidate" else None,"trade_role":None,"key_flaw":flaw,"gate_version":"v2026-12-09","family":family,"relatives":relatives,"trials":trials,"deployment":None,"date_updated":DATE}
def main():
    cat = json.load(open(os.path.join(HERE, "catalog.json"))); ideas = cat["ideas"]; by_id = {x["id"]: x for x in ideas}
    results = {}
    for f in glob.glob(os.path.join(HERE, "results_*.json")):
        results[os.path.basename(f)[8:-5]] = json.load(open(f))
    for q in ORDER:
        slug, fam, rule = spec_rows[q]; o = results[q]; eid = ids[q]
        meta = ("%s 实测（muse，全猎场第十二轮，类别 D；quant-100 100 行逐行枚举后未测行整批补测，预注册 backtests/2026-12-15/PRE_REGISTER_batch*.md）。"
                "亲戚：r104-adaptive-asset-allocation、r196-quant100-033-ibs-spy（同源 quant-100 不同行，规则见 claim）；本轮同批 %s 起。"
                "窗口 %s→%s，%d 期，分割点 %s，%s 腿。缺陷：%s %s %s") % (DATE, ids[ORDER[0]], o["window"]["start"], o["window"]["end"], o["window"]["n_periods"], o["window"]["split_date"], o.get("trades_legs"), FLAW_Q, rescue_text(q, o), CODE)
        if q == "q096":
            meta += " 独立复核 recheck_q096.py（手写 OLS/NW，不 import gate.py）：alpha 年化 +2.06%、t_ols 2.65/t_nw 2.71、留出段 t 1.43，与主回测（+2.05%、t 2.62、留出段 t 1.31）接近，差为 bill 近似口径。候选 t 离暂定线 3.0 差 0.38、离 win 门 3.69 差 1.07。"
        if q == "q100":
            meta += " q100 复合的 002/095 月频矩阵以日频信号近似（未做月末冻结），口径偏差明标。"
        notes = notes_for(eid, o, meta)
        if o["tier"] == "candidate":
            notes = "【候选】" + notes
        ideas.append(entry(eid, "quant-100 %s %s（%s）" % (q[1:], slug, fam), "github", "Essa-Shakeel quant-100 SPEC.md",
            "https://github.com/Essa-Shakeel/quant-100", rule, "quant100-" + fam.split(" ")[0].replace("/", "-"),
            ["r104-adaptive-asset-allocation", "r196-quant100-033-ibs-spy"], FLAW_Q, 100, o, notes))
    EXTRA = [
        ("ah1","Correlation Neglect 行业截面延续/反转（KF49 改编）","paper","Guo & Wachter NBER WP 35753","https://www.nber.org/papers/w35753","M2 月按 M1 行业超额多前10空后10，下季 M1 按 M2 超额反向，M3 空仓，月频。","correlation-neglect",["r79-spy-earnings-calendar-composite4","r330-kf49-industry-momentum"],"KF49 是代理改编（原文 SIC 自建行业）；空仓月记 RF；借券只扣下限。",1,"A"),
        ("ah2","FOMC 前一周异象复合持有（KF 五因子改编）","paper","Xiao SSRN 7745098","https://www.ml-quant.com/papers/ssrn/7745098/","KF 日度 SMB/HML/RMW/CMA/Mom 等权复合，仅预定 FOMC 公告日前 5 交易日持有。","fomc-anomaly-timing",["r127-fomc-skew-tail","r352-kf-us-smb"],"纸面因子不可直接下单；进出成本按 5bps 近似；FOMC 日期 Fed 官网解析 204 次。",1,"A/H"),
        ("rssb","Return Stacked RSSB 100/100 全球股票+国债梯子（月度再平衡）","blog","Return Stacked ETFs RSSB 产品简报","https://www.returnstackedetfs.com/rssb-product-brief/","月末再平衡 100% VT + 25%×(SHY/IEI/IEF/TLT) −100% BIL 融资。","return-stacking",["r15-stacked-trend","r2-risk-parity-levered"],"ETF 代理期货梯子；VT 2008-06 上市窗口只含危机后半段；融资用 BIL 近似。",1,"C"),
        ("cooper180","Cooper 180's SPY 多头（出场改编版）","book","Cooper《Hit and Run Trading》","https://cooperhitandruntrading.com/wp-content/uploads/2023/12/jeff-cooper-hit-and-run-success-guide.pdf","两日收盘位置翻转+SMA10/50 过滤+第3天突破入场，止损第2天低点、最长5日。","cooper-setups",["r336-cooper-expansion-breakout","r196-quant100-033-ibs-spy"],"出场为改编（原书 trim-and-trail 带主观）；入场以收盘计保守；99 笔成交。",1,"E"),
        ("holygrail","Raschke Holy Grail 九行业 ETF 篮子多头（改编）","book","Raschke & Connors《Street Smarts》","https://maxmarkets.app/strategies/raschke/","ADX14>30 强趋势回踩 EMA20，次日突破入场，每信号 1/9 仓。","raschke-setups",["r333-raschke-80-20-spy","r14-holy-grail"],"ETF 篮子改编（原书个股/期货）；与 r14-holy-grail 同名不同物；ES 日内版负证据见 HUNT 笔记。",1,"E"),
        ("q069b","quant-100 069 抢救：TLT 月末5日+次月头3日窗","github","Essa-Shakeel quant-100（抢救变体）","https://github.com/Essa-Shakeel/quant-100","TLT 持月末5日+次月头3日，其余现金。","quant100-seasonality",[ids["q069"],"r104-adaptive-asset-allocation"],FLAW_Q,101,"D"),
        ("q099b","quant-100 099 抢救：GTAA Aggressive + 波动目标缩放","github","Essa-Shakeel quant-100（抢救变体）","https://github.com/Essa-Shakeel/quant-100","q099 原权重×min(1,0.12/组合126日波动)，月频。","quant100-ensemble",[ids["q099"],"r104-adaptive-asset-allocation"],FLAW_Q,101,"D"),
        ("q045b","quant-100 045 抢救：vol regime 改月末检查 SPY/TLT","github","Essa-Shakeel quant-100（抢救变体）","https://github.com/Essa-Shakeel/quant-100","月末 vol20<vol120 持 SPY 否则 TLT。","quant100-volatility",[ids["q045"],"r104-adaptive-asset-allocation"],FLAW_Q,101,"D"),
    ]
    for key, title, source, sname, url, claim, family, relatives, flaw, trials, cat_letter in EXTRA:
        o = results[key]; eid = ids[key]
        meta = ("%s 实测（muse，全猎场第十二轮，类别 %s；预注册 backtests/2026-12-15/PRE_REGISTER_batch*.md）。"
                "亲戚：%s。窗口 %s→%s，%d 期，分割点 %s，%s 腿。缺陷：%s 放弃救援：信号全窗口/留出段不够强，改参数即调参。 %s") % (
                DATE, cat_letter, "、".join(relatives), o["window"]["start"], o["window"]["end"], o["window"]["n_periods"], o["window"]["split_date"], o.get("trades_legs"), flaw, CODE)
        ideas.append(entry(eid, title, source, sname, url, claim, family, relatives, flaw, trials, o, notes_for(eid, o, meta)))
    eid = ids["gsmom"]
    ideas.append(entry(eid, "GS Momentum Builder Multi-Asset Class Index（GSMBMAC，ETF 代理改编待测）", "paper",
        "Solactive GSMBMAC 方法论", "https://www.solactive.com/downloads/GSMBMAC.pdf",
        "每月对 3/6/9 月回望各解波动≤4.5% 约束下收益最高权重、三期平均+日度 5% 波动 cap。",
        "qis-momentum-builder", ["r104-adaptive-asset-allocation", "r331-sp500-dynamic-veqtor"],
        "ETF 代理与原期货指数差异；并列最优 tie-breaking 方法论未写，预注册定死前不测。", 1, None,
        "%s 新点子（muse，全猎场第十二轮，类别 C）。状态：backlog——优化 tie-breaking 须预注册定死（建议取离上月权重最近者），BWX 合并欧日国债腿窗口约 2007-10 起 19.2 年。亲戚：r104-adaptive-asset-allocation、r331-sp500-dynamic-veqtor。" % DATE))
    for key, eid, desc in [("r419","r419-acm-term-premium-ief","ACMTP10 上月>0 持 IEF 否则现金，月频；xlrd 解析 NY Fed xls 解锁"),
                           ("r420","r420-gpr-timing-spy","上月 GPR≤expanding 中位数（≥60月）持 SPY 否则现金，月频；xlrd 解析 GPR xls 解锁")]:
        o = results[key]; x = by_id[eid]
        meta = ("%s 探索性回测（muse，全猎场第十二轮；exploratory，不合规、不计测试量）：%s；腿次 %s <100 判 blocked。"
                "窗口 %s→%s，%d 期。缺陷：%s。放弃救援：改阈值凑切换是调参。%s") % (
                DATE, desc, o.get("trades_legs"), o["window"]["start"], o["window"]["end"], o["window"]["n_periods"],
                "ACM 模型每月重估修订历史" if key == "r419" else "GPR 历史修订", CODE)
        x["status"] = "backlog"; x["verdict"] = "blocked"; x["result"] = result_block(o, o.get("trades_legs", 0))
        x["notes"] = notes_for(eid, o, meta); x["updated_by"] = "muse"; x["date_updated"] = DATE; x["gate_version"] = "v2026-12-09"
    cat["updated"] = DATE
    with open(os.path.join(HERE, "catalog_new.json"), "w") as f:
        json.dump(cat, f, ensure_ascii=False, indent=1); f.write("\n")
    print("ideas", len(ideas), "new", ids[ORDER[0]], "->", ids["gsmom"])
if __name__ == "__main__":
    main()
