# PRE_REGISTER batch3（2026-12-19 冻结，猎手候选 r681-r691）

gate v2026-12-09，n_eff=450，win t≥3.69；月频 70/30、日频 80/20 int() 向下取整；
5bps/10bps 硬门/20bps 标注；现金 CASH=max(0,1-多头和)，rebate=0，借券下限 0.5%/年；
腿次<100 blocked 探索性。信号收盘算、次日执行（strat_daily 权重次日生效，收盘价近似）。

- r681 KH-002 TIP 门控轮动（Tactfolio v2，作者 4 版 trials≥4）：周五决策。
  门：TIP>月末收盘 12 月均线 且 13612W=(12r1+4r3+2r6+r12)/19>0（月末收益）。
  门开：SPY/EFA/EEM/VNQ/IEF/DBC/GLD 按 12 月收益 top4 等权；门关：SPY>SMA10 持 TLT 否则 UUP。
  窗口 2007-03→2026-12，月末信号+周调，按月频口径评估（日收益聚合月，70/30）。
  亲戚 r427/r428 CAA、r364。作者自报同日成交，本版次日执行。
- r682 SPY/VIX 门控做多 GBP/USD（QS Intermarket）：SPY<SMA21 且 VIX<40 持 GBPUSD=X，
  否则现金。日频 2006→2026。现货价不含息差，披露。亲戚 r3-fx-monthend-fix。
- r683 BTC/ETH 双趋势票（open-familyoffice，trials=2）：月末权重，每币 25%×(QQQ>SMA200)
  +25%×(币>SMA200 日历日)，余现金。ETH 预热后 2016-03→2026-11 月频评估，crypto 全历史含 2022。
  亲戚 r278、r670。作者自证 2022 后失效。
- r684 收益型 ETF 动量轮动（猎手组装）：PFF/CWB/AMLP/HYG/EMB/VNQ 月末 6 月收益 top2 等权。
  窗口 2011-03→2026-11 月频。池子事后挑、6 月回望猎手定，只测一版。亲戚 r665/r666/r629 对冲模板。
- r685 Connors 累计 RSI(2) 篮子：16 ETF（SPY QQQ IWM EFA EEM GLD TLT+9 行业），槽位 1/16，
  收盘>SMA200 且 RSI2 两日和<50 入场，RSI2>65 出场。日频 2006→2026。
  亲戚 sweep-rsi2-connors、r430。Y=50 版理由=交易数门。
- r686 Chan Kalman 配对 EWC/EWA：delta=1e-4，e<-1√Q 多价差、e≥0 平，e>+1√Q 空价差、e≤0 平；
  多腿权重 1/(1+β)、空腿 β/(1+β)（β 截 [0,3]）。日频 2006→2026。亲戚 r128 OLS 版 blocked（估计法不同）。
- r687 Raschke Anti：SPY/QQQ/IWM/TLT/GLD 槽位 1/5，%K7 平滑4、%D10；%D 连升 3 日且 %K 下钩后上钩做多，
  镜像做空，持有 5 日。日频 2006→2026。5 日出场为改编。亲戚 r500/r333。
- r688 Elder Force Index(2)：SPY，收盘>EMA22 且 FI2 转负做多、转正出；镜像做空。日频 2006→2026。
  亲戚 r655 Impulse。
- r689 台湾 0056/0050 相对动量：月末 12 月收益高者全仓，美元口径（除 TWD=X）。
  窗口 2010-02→2026-11 月频。亲戚 r287 二八。
- r690 中证转债/沪深300 轮动：**数据门未过不测**——新浪 000832 序列截断 2012-09→2018-12，
  东财 push2 本机 IP 限流。记 backlog。F-3 中证红利同理（000922 截断至 2019-01 + 价格指数缺分红）记 backlog r695。
- r691 宏观公布日持有 SPY（Savor-Wilson）：公布日=FOMC 声明日∪CPI∪就业（实际发布日，
  BLS 日历经 ZipLime HF 数据集、FOMC 经 fed 官网解析，2020 紧急会议用声明日 3/3、3/15、3/23）。
  前一交易日收盘买、公布日收盘卖，其余现金。窗口 2010-01→2026-12 日频（日历数据 2010 起）。
  亲戚 r18-fomc-drift、r67、r497。
- AH-2 半方差截面、AH-3 crypto 上行特质方差、AH-4 锁定期：工程型，记 backlog r692/r693/r694 排队，
  本轮不测（AH-2 需时点成分面板、AH-3 需枚举永续宇宙+funding 结算、AH-4 需 EDGAR 解析）。
