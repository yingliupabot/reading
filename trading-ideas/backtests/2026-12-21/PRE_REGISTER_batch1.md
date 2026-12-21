# PRE_REGISTER batch1（2026-12-21 轮，backlog 排队条目 r757/r761-r766/r768）

冻结日期 2026-12-21（回测前）。门 v2026-12-09，gate.py 线上版（本轮重拉，test_gate ALL OK），
evaluate(n_eff=450)，win t≥3.69，暂定 3.0-3.69，候选 2-3，<2 killed；留出段月度 70/30、
日度 80/20，int() 取整，留出 alpha>0 且 t≥1 且 Sharpe>0；成本 5bps 基准、10bps 硬门
（10bps 档须非 killed）、20bps 仅标注；空头借券 0.5%/年下限（期货腿除外，见 r761）；
现金腿 CASH=max(0,1-多头权重和)，做空回款不计息；RF Ken French，Sharpe rf=0；
FF5+Mom 二次验证；标签四条件。数据源 Yahoo chart API 复权 OHLC（2026-12-21 拉取，
美股至 2026-12-18），Treasury FiscalData API（r757）。窗口封顶 2006 起（暖机可用更早价格，
评估窗不早于 2006-01，r761/r763 月频评估 2007-01 起因 IEI/信号暖机，明标）。

## r757 弱国债拍卖后做多 IEF 5 日
来源 Bianco fact5（catalog claim）；亲戚 r3-treasury-auction-cycle（拍卖周期日历效应，差在
本条用 bid-to-cover 弱势触发）。规则：10 年期国债 Note 拍卖（FiscalData auctions_query，
security_type=Note, term=10-Year），bid_to_cover_ratio ≤ 此前 12 次同类拍卖的 25 分位
（只用历史）→ 拍卖日后第 1 个交易日起 100% IEF 持有 5 个交易日，否则现金计息。
重叠取并集（不叠加）。日频评估 2006-01→2026-12-18，80/20。交易数=触发次数×2 腿。

## r761 WisdomTree Managed Futures 复现
来源 SEC 招募书+WisdomTree 博客（catalog）；亲戚 r475/r614（少资产趋势）。
池 23（原 24，可可 CC=F Yahoo 仅 1 行数据坏，剔除明标改编）：16-1 商品期货
CL/NG/RB/HO/ZS/ZC/ZW/GC/SI/HG/LE/HE/KC/CT/SB（=F 连续，滚动收益含在拼接价内，
Yahoo 拼接缺陷披露）+ 6 CME 外汇期货 6A/6B/6C/6E/6J/6S=F（2026-12-21 回测前修正：现货 AUDUSD=X 仅 2006-05 起不够 36 月波动暖机，期货与原规则一致且 2002 起；未见本条结果）+ ZN/ZB。每月末：36 月滚动月收益波动剔最高 3（23-3=20），余 20 各
5% 名义；3/6/12 月收益符号投票：3:0 满仓、2:1 上 2/3（余现金）；能源 CL/NG/RB/HO
空信号→0 仓，权重按比例分给其余非零品种（缩放至总名义≤100%）。现金腿
max(0,1-多头和) 计 RF；期货无借券费（保证金口径，披露与股票空头不同）。
月频评估 2007-01→2026-11（信号/波动暖机用 2002 起价格），70/30。

## r762 MSCI Adaptive 动量信号六因子 ETF
来源 MSCI 方法论 Appendix II（catalog）；亲戚 r607/r104。组件 USMV/HDV/QUAL/MTUM/
VLUE/RSP。决策日 1/4/7/10 月末（评审前月末近似，披露）：3 个月（63 交易日）收益/
日收益标准差排名 1-6，权重 rank/21，季内漂移。日频评估（季度调仓、日收益，
2013-11→2026-12-18 约 13.1 年 >日频 10 年下限；月频期数不足故登记日频），80/20。

## r763 WisdomTree Efficient Core 90/60
来源 WisdomTree 官方（catalog）；亲戚 r563/r2-riskparity。目标 SPY 90% +
SHY/IEI/IEF/TLT 各 15%，现金 -50%（融资按 RF 计息扣减，即收益-0.5*rf 近似期货
超额口径）。季度末（2/5/8/11 月末）再平衡；季内任一腿权重偏离目标 >5pp 次日再平衡。
月频评估 2007-02→2026-11（IEI 2007-01 上市），70/30。腿次计每次再平衡变动腿。

## r764 Cooper Lizard 九行业 ETF 篮子
来源 Cooper《Hit and Run》公开指南（catalog）；亲戚 r336/r499/r333。
篮子 XLK/XLF/XLE/XLV/XLI/XLP/XLU/XLY/XLB 各 1/9 槽。多 setup 日 t：low_t 为
10 日最低且 < 前 9 日最低，open 与 close 均在当日 range 顶部 25%；t+1 若 high>
high_t×1.0015（原书 +0.15 美元/1 tick，复权价下改百分比，明标）以 max(open,触发价)
买入，当日收盘卖。空镜像。槽位不叠加，闲置现金计 RF，空头借券 0.5%/年按日。
日频 2006-01→2026-12-18，80/20。交易数=成交笔数。

## r765 Williams Alligator+Fractals
来源 Trading Chaos 公开规则（catalog）；亲戚 sweep-awesome-osc。
篮子九行业+SPY 各 1/10 槽。Median price SMMA：Teeth=SMMA8 前移 5（t 日可用值=
截至 t-5 的 SMMA8，无未来函数）。Up fractal（中心 bar 高于左右各 2 根，t 日确认
中心 t-2）且 fractal 高点 > Teeth → buy-stop=fractal 高点×1.0001 挂单，新同向
fractal 替换；down 镜像。成交价 max(open,stop)（空 min）。出场：多仓收盘 < Teeth
当日收盘平；空镜像。反向 stop 成交时先平后反手。闲置现金计 RF，借券 0.5%/年。
日频 2006-01→2026-12-18，80/20。

## r766 四基 ETF 动量评分轮动
来源 IntoQuant 069（catalog）；亲戚 r287/r364。池 510180.SS/159915.SZ/513100.SS/
518880.SS（Yahoo 复权）。每日收盘 25 日对数价加权回归（权重 1→2 线性递增至最近），
score=(exp(252β)-1)×加权R²；持分数∈(0,5] 最高者满仓，无合格持现金（USD RF 计息，
人民币现金口径差披露；513100 溢价、未复权分红缺陷披露）。次日生效（close-to-close
近似原文次日开盘，披露）。评估日历=四 ETF 共同交易日，SPY 收益按 asof 对齐。
日频 2013-09→2026-12-18，80/20。先数切换腿次，<100 降 blocked 不出判定。

## r768 上证连续两日放量且两日都涨持有 20 日
来源雪球策略派量化账本（catalog）；亲戚 r78/r16。上证综指 000001.SS（Yahoo，
量价；无对应 ETF 载体缺陷披露，价格指数不含分红）。信号日 t：vol_t>vol_{t-1}>
vol_{t-2} 且 close 两日均涨 → t+1 起一档 5% tranche 持有 20 交易日（t+1..t+20
收盘收益），上限 100%，闲置现金计 USD RF（口径差披露）。日历=上证交易日，
SPY asof 对齐。日频 2006-01→2026-12-18，80/20。交易数=事件数。

救援规则：每条 killed 按死因抢救至多 1 次（新 id 后缀 b，另写 PRE_REGISTER_rescue.md），
或写明放弃理由。trials：每条主版本 1，抢救另记。
