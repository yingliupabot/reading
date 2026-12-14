# PRE_REGISTER batch7（2026-12-14 冻结，C/E 猎手候选，动手前）

gate v2026-12-09，n_eff=450，win t≥3.69/暂定 3–3.69/候选 2–3/killed<2；留出段日频后 20% alpha>0、t≥1、Sharpe>0；10bps 硬门。日频：信号收盘 t 定权重、t+1 持有（Chan 跳空除外：开盘入场收盘平）；成本单边 5bps×Σ|Δw|（跳空版进出各 5bps），10/20bps 同式；空头借券 0.5%/年；现金 RF。数据 Yahoo 日线复权（chart API），窗口 2006-01 起至 2026-12-11（末完整日），交易腿 <100 判 blocked。

- r429 S&P Daily Risk Control 10%：K=min(1.5, 10%/max(EWMA0.94,EWMA0.97 年化波动))，波动由截至 t 的日收益 EWMA 方差年化；收益=K*SPY+(1-K)*RF-成本。亲戚 r331/r332/r337，波动控制家族第 4 条。
- r430 Connors RSI(4) 25/55 基础版；r431 Connors R3；r432 Connors 3-Day High/Low：规则见 HUNT_catCEFH.md E-1..E-3，SPY 多/现金，RSI Wilder。亲戚 sweep-rsi2-connors、r272。
- r433 Carver EWMAC 六速度 ETF 篮子（改编明标）：篮子 SPY/QQQ/EEM/EWJ/GLD/TLT/IEF/USO；六速度 2/8..64/256，scalar 用 Carver 书值 10.6/7.5/5.3/3.75/2.65/1.87，forecast=clip(scalar*(EMAf-EMAs)/35日价格变化标准差,±20) 六速等权；权重=(F/10)*(15%/资产年化波动)/8，单资产 cap 50%。亲戚 r89/r90。
- r434 Clenow 突破 ETF 篮子多空（改编明标）：同篮子；EMA50>EMA100 且收盘创 50 日新高做多、反之新低做空；3×ATR(20) trailing stop 唯一出场；权重=1%/(ATR/价)/8 cap 25%。亲戚 r16-clenow、sweep-donchian。
- r435 Chan 开盘跳空反转 SPY 日内：gap=open/昨收-1，|gap|>过去 20 日 gap 标准差时反向开盘入场、收盘平；非触发日现金。Yahoo open 价口径风险明标。亲戚 overnight 家族。
- F-1 格雷厄姆指数、H-1 Fed 净流动性：数据探针未通，记 backlog r436/r437 不测。
救援：killed 后针对死因救一次或写明放弃；参数微调收敛已杀家族的不救。
