# PRE_REGISTER batch1（2026-12-18，backlog 解锁批）
门 v2026-12-09，gate.py evaluate(n_eff=450)，win t≥3.69，暂定[3,3.69)，候选[2,3)，killed<2；留出段月频70/30 alpha>0,t≥1,Sharpe>0；5bps基准/10bps硬门/20bps标注；现金 CASH=max(0,1-多头权重和)，纯多头不受影响；借券无空头不涉及。数据 Yahoo adjclose。窗口月频≥15年含熊市，交易腿次≥100否则blocked探索性。

## r427 CAA Defensive / r428 CAA Offensive（Keller, Butler & Kipnis 2015, SSRN 2606884）
- universe（PortfolioWiser表版，与TuringTrader"5市场股票+高收益+10年国债+T-bill"一致；另一二手页VNQ/GLD版不一致，弃用并注明）：SPY EFA EEM QQQ EWJ HYG IEF BIL。BIL 2007-05上市，窗口自2008-06（需12月回望+协方差）→2026-11，约18.5年月频。注：2008熊市部分覆盖（6月起）。
- 月末：mu_i = mean(R1,R3,R6,R12)（月收益口径，13612U）；Sigma = 近12月日收益协方差年化。
- 优化：max mu'w s.t. sqrt(w'Sigma w)=TV（r427 TV=5%，r428 TV=10%），sum w=1，0≤w，风险资产(SPY/EFA/EEM/QQQ/EWJ/HYG)各≤25%，IEF/BIL不限。若TV不可达（前沿最高波动<TV或最低>TV）取前沿上波动最接近TV者。实现：lambda扫描 max mu'w - lambda*w'Sigma w 取波动最接近TV的解（CLA等价前沿近似，注明）。
- 亲戚 r104 AAA（同作者动量优化、已win旧门后killed）、r214 HAA、r364。家族 keller-taa，本条2版本。

## r504 GS Momentum Builder Multi-Asset Class（GSMBMAC, Solactive方法论2022-01）
- ETF代理8腿：SPY(美股) VGK(欧股) EWJ(日股) IEF(美债) BWX(国际债，合并德日) USO(原油) GLD(金) + CASH。BWX 2007-10上市，窗口2008-08（9月回望）→2026-11，约18.3年。
- 月末对3/6/9月回望各解：max 回望期组合收益 s.t. 回望期年化波动≤4.5%，sum=1，w≥0，类上限：SPY≤30%，VGK/EWJ各≤30%，IEF≤100%，BWX≤60%，USO/GLD各≤25%，CASH≤100%。三期权重平均。tie-breaking：目标差<1e-6时取离上月权重L1最近者（SLSQP多起点近似，注明）。
- 日度5%波动cap：近63日Base组合实现波动>5%时按5/vol比例缩至CASH，每日检查。收益日频聚合月频判定（策略月频调仓+日度风控，判定用月收益，分割70/30）。
- 指数本身扣0.5%/年成本+超额口径，本复现为总收益口径+5bps交易成本，注明差异（对策略有利）。
- 亲戚 r104、r331 VEQTOR、r427/r428。家族 qis-voltarget-momentum。
