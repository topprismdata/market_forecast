# C. 这个想法在什么条件下才真正有用？

## C1. 适用的模型类别

【工程】如果未来系统能够区分不同时间尺度上的市场机制，那么你的思想会有明显的研究价值。但其实现形式应该从「分级采样」升级为「多时间尺度建模」。

| 模型类别 | 预测或优化目标 | 适用时间尺度 | 与当前 v0 的区别 |
|---|---|---|---|
| 长期战略资产配置 | 长期预期收益、协方差 | 月、季、年 | 不预测次日涨跌 |
| 季度跨资产信号 | 未来季度累计收益或相对排名 | 月、季 | 标签为多日累计收益 |
| Regime 转移模型 | 市场状态及状态转移概率 | 日、周、月 | 预测隐含市场状态 |
| 低频因子暴露模型 | 宏观、估值、盈利等因子暴露 | 月、季 | 存在独立解释变量 |
| HAR 波动率模型 | 未来条件波动率 | 日、周、月 | 同时表达多个波动尺度 |
| MIDAS 混频回归 | 给定 horizon 的收益或波动率 | 混合频率 | 显式建模不同频率的信息贡献 |

其中，后两种模型最值得你的体系未来研究。

### HAR：最接近你原始直觉的成熟模型

【文献】Corsi（2009），[A Simple Approximate Long-Memory Model of Realized Volatility](https://doi.org/10.1093/jjfinec/nbp001)。

经典 HAR-RV 模型通过不同时间尺度的波动率成分预测未来波动率，并取得了良好的实证预测表现。<Cite refs={["turn958615search3"]}/>

其思想可以概括为：

\[
\hat v_{T}=
c+\beta_d v^{(d)}_{T-1}
+\beta_w v^{(w)}_{T-1}
+\beta_m v^{(m)}_{T-1}
\]

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 340 214" width="100%">
    {#each [{y:12,l:"短期波动",sub:"最近1日",n:1,c:"#3978b5"},{y:62,l:"中期波动",sub:"最近5日",n:5,c:"#188675"},{y:112,l:"长期波动",sub:"最近22日",n:22,c:"#9570c4"}] as m}
      <text x="8" y={m.y+11} fontSize="11" fontWeight="600" fill="currentColor">{m.l}</text>
      <text x="8" y={m.y+25} fontSize="9" fill="currentColor" opacity=".65">{m.sub}</text>
      {#each Array.from({length:22},(_,i)=>i) as j}
        <rect x={94+j*7} y={m.y+2} width="5.5" height="24" rx="1.2" fill={m.c} opacity={j>=22-m.n?1:.09}/>
      {/each}
      <path d={`M254 ${m.y+14} H270 V161 H170 V175`} fill="none" stroke={m.c} strokeWidth="1.5"/>
    {/each}
    <rect x="91" y="175" width="158" height="34" rx="5" fill="#3978b5" fillOpacity=".10" stroke="#3978b5"/>
    <text x="170" y="189" textAnchor="middle" fontSize="11" fill="currentColor" fontWeight="600">未来单日波动率预测</text>
    <text x="170" y="202" textAnchor="middle" fontSize="9" fill="currentColor">不同尺度分别估计贡献</text>
  </svg>
  <caption>多尺度特征可以共同预测同一个单日标签，不必降低历史训练样本的采样频率。</caption>
</box>

但是原版 HAR-RV 使用已实现波动率，你没有分钟线，因此只能在未来实验中构造基于日收益平方的 HAR-like 代理模型，不能宣称完整复现 HAR-RV。

### MIDAS：混频数据的规范建模方式

【文献】Ghysels, Santa-Clara & Valkanov（2006），[Predicting Volatility: Getting the Most Out of Return Data Sampled at Different Frequencies](https://doi.org/10.1016/j.jeconom.2005.01.004)。

这篇研究直接处理不同采样频率的收益数据如何用于波动率预测，并通过参数化权重结构比较不同历史长度和频率的信息贡献。实证结果表明，适当的混频建模可以改善波动率预测。<Cite refs={["turn463368search1","turn463368search11"]}/>

但 MIDAS 的核心不是把不同频率的标签混在一起，而是：

- 预测目标的 horizon 固定。
- 输入变量可以具有不同频率。
- 不同频率之间的关系由明确的模型及权重函数表达。
- 使用同一个目标进行样本外验证。

**你的原始直觉更接近 HAR 和 MIDAS，而不是历史数据稀疏抽样。**

## C2. 如果未来引入多 horizon，频率应该如何对齐？

【推导】设预测日期为 \(T\)，预测跨度为 \(h\) 个交易日。沿用你当前 H_CLOSE_1 的锚点定义：

\[
y_T^{(h)}=\frac{C_{T+h-1}}{C_{T-1}}-1
\]

这可以确保当 \(h=1\) 时，与现有标签完全一致。

| 预测目标 | horizon | 推荐原始数据频率 | 非重叠标签步长 |
|---|---:|---|---:|
| H_CLOSE_1 | 1日 | 日频 | 1日 |
| H_CLOSE_5 | 5日 | 日频 | 5日 |
| H_CLOSE_10 | 10日 | 日频 | 10日 |
| H_CLOSE_21 | 21日 | 日频 | 21日 |
| H_CLOSE_63 | 63日 | 日频 | 63日 |

这里最重要的原则是：**即使预测季度收益，也没有必要把原始日线降采样为季度数据。**

【工程】推荐频率对齐规则：

\[
\begin{aligned}
\text{原始频率}&=1\text{交易日}\\
\text{标签跨度}&=h\\
\text{非重叠评估步长}&=h\\
\text{预测发布步长}&=1\text{交易日（可选）}
\end{aligned}
\]

每日发布季度预测也是合法的，只是相邻预测的标签存在高度重叠，不能视为独立样本。

此时需要冻结非重叠评估队列，或者使用能够处理重叠与序列依赖的统计方法。训练时还必须保证标签结束日期早于预测截止日期。

# D. 可引用的实证研究

我将文献分成三个证据等级：

- **直接相关**：研究采样频率与预测跨度。
- **方法相关**：研究窗口长度、历史权重和参数稳定性。
- **间接相关**：研究收益预测的样本外有效性。

这三种证据不能混用。

| 文献（已联网核验） | 实证结果 | 与本项目的关系 |
|---|---|---|
| Andersen, Bollerslev & Lange（1999），[Forecasting Financial Market Volatility: Sample Frequency vis-à-vis Forecast Horizon](https://doi.org/10.1016/S0927-5398(99)00013-4) | 外汇波动率研究发现，即使预测跨度达到1个月，从月频提升至日频、小时频，也可能明显改善预测 | **直接相关**，不支持随意降低频率 |
| Welch & Goyal（2008），[A Comprehensive Look at the Empirical Performance of Equity Premium Prediction](https://doi.org/10.1093/rfs/hhm014) | 大量传统股权溢价预测变量样本外表现较差，模型关系不稳定 | 间接相关，强调基线和前瞻验证 |
| Campbell & Thompson（2008），[Predicting Excess Stock Returns Out of Sample: Can Anything Beat the Historical Average?](https://doi.org/10.1093/rfs/hhm055) | 引入弱经济约束后，不少模型可优于历史均值，但样本外解释力仍然很小 | 间接相关，支持简单约束模型 |
| Poon & Granger（2003），[Forecasting Volatility in Financial Markets: A Review](https://doi.org/10.1257/002205103765762743) | 系统梳理波动率模型、数据频率、预测评估及实际波动率测量问题 | 方法相关，说明评估口径的重要性 |
| Inoue, Jin & Rossi（2017），[Rolling Window Selection for Out-of-Sample Forecasting with Time-Varying Parameters](https://doi.org/10.1016/j.jeconom.2016.03.006) | 基于预测损失选择窗口，在模拟及部分宏观预测中改善表现 | 方法相关，支持窗口优化 |
| Hansen & Lunde（2005），[A Forecast Comparison of Volatility Models: Does Anything Beat a GARCH(1,1)?](https://doi.org/10.1002/jae.800) | 比较330种模型，GARCH基线在外汇上表现强健，但股票数据存在更优模型 | 方法相关，支持基线优先 |
| Ghysels et al.（2006），[Predicting Volatility: Getting the Most Out of Return Data Sampled at Different Frequencies](https://doi.org/10.1016/j.jeconom.2005.01.004) | MIDAS混频模型可以改善已实现波动率预测 | 直接相关，但需要显式混频模型 |
| Corsi（2009），[A Simple Approximate Long-Memory Model of Realized Volatility](https://doi.org/10.1093/jjfinec/nbp001) | 不同时间跨度的波动率成分可以共同改善预测 | 支持多尺度建模，而非历史降采样 |

<Cite refs={["turn160485search1","turn599060search8","turn160485search11","turn599060search1","turn599060search7","turn160485search0","turn463368search11","turn958615search3"]}/>

## D1. 最值得重点阅读的三篇论文

<row align="start">
  <box background="surface-secondary" radius="md" size="44px" align="center" justify="center"><icon name="book-open" size="xl"/></box>
  <box flex={1} gap={1}>
    **第一优先：Andersen et al.（1999）**

    直接回答采样频率与预测跨度之间的关系。尤其重要的是，它发现长 horizon 预测也可能从高频数据中受益。

    <text size="sm"><Link url="https://doi.org/10.1016/S0927-5398(99)00013-4">论文原文</Link></text>
  </box>
</row>
<divider/>
<row align="start">
  <box background="surface-secondary" radius="md" size="44px" align="center" justify="center"><icon name="book-open" size="xl"/></box>
  <box flex={1} gap={1}>
    **第二优先：Pesaran, Pick & Pranovich（2013）**

    从理论上回答历史数据应该如何赋权，直接涉及单步预测及结构突变问题。

    <text size="sm"><Link url="https://doi.org/10.1016/j.jeconom.2013.04.002">论文原文</Link></text>
  </box>
</row>
<divider/>
<row align="start">
  <box background="surface-secondary" radius="md" size="44px" align="center" justify="center"><icon name="book-open" size="xl"/></box>
  <box flex={1} gap={1}>
    **第三优先：Corsi（2009）**

    提供一个把短期、中期、长期机制融合起来的成熟模型结构，最接近你原始设计思想的合理实现。

    <text size="sm"><Link url="https://doi.org/10.1093/jjfinec/nbp001">论文原文</Link></text>
  </box>
</row>

## D2. 文献证据边界

【文献】本轮没有核验到一项直接满足以下全部条件的实证研究：

- 美股指数及11个板块；
- 单日收盘到收盘收益标签；
- 比较按历史年龄分配季度、月、双周、周、日频；
- 单常数 alpha 加滚动标准差；
- 使用上涨概率及分位数的样本外评分。

因此，不能声称已有实证证明你的具体方案一定失败。

本轮能够成立的结论是：**现有文献支持窗口选择、历史加权和多尺度建模，但不足以支持你提出的五级采样规则；直接混合不同周期收益还存在可以通过数学推导确认的统计口径错误。**

# E. 结论与建议

## E1. 是否进入当前体系？

<box border radius="lg" padding={3} gap={2}>
  <row align="center">
    <title size="lg">设计准入裁决</title>
    <spacer/>
    <badge color="danger">NO-GO · v0</badge>
  </row>
  <divider/>
  <row>
    <box flex={1}>历史数据按年龄分级降采样</box>
    <text color="danger" weight="medium">拒绝</text>
  </row>
  <row>
    <box flex={1}>保留完整日频历史数据库</box>
    <text color="success" weight="medium">通过</text>
  </row>
  <row>
    <box flex={1}>60日等权波动率基线</box>
    <text color="success" weight="medium">保留</text>
  </row>
  <row>
    <box flex={1}>EWMA 0.94 影子实验</box>
    <text color="success" weight="medium">建议准入</text>
  </row>
  <row>
    <box flex={1}>Alpha 时间衰减加权</box>
    <text color="secondary" weight="medium">待验证</text>
  </row>
  <row>
    <box flex={1}>HAR-like / MIDAS / GARCH</box>
    <text color="secondary" weight="medium">后续研究</text>
  </row>
  <row>
    <box flex={1}>多 horizon 预测</box>
    <text color="secondary" weight="medium">独立扩展</text>
  </row>
</box>

## E2. 最接近你需求的替代体系

【工程】我建议将历史数据的三个用途进行彻底分离。

<box border radius="lg" padding={3} gap={2}>
  <box background="surface" radius="md" padding={3} align="center">
    **完整日频历史数据库**

    <caption>约9,500个交易日 · 不降采样 · 不填补缺失</caption>
  </box>
  <svg viewBox="0 0 330 35" width="100%" height="35px">
    <path d="M165 0 V14 H55 V32 M165 14 V32 M165 14 H275 V32" fill="none" stroke="currentColor" strokeOpacity=".5" strokeWidth="1.5"/>
    {#each [55,165,275] as x}
      <path d={`M${x-4} 26 L${x} 33 L${x+4} 26`} fill="none" stroke="currentColor" strokeOpacity=".5"/>
    {/each}
  </svg>
  <grid columns={3} gap={2}>
    <grid-item>
      <box border radius="md" padding={2} align="center" gap={1}>
        **参数研究**
        <caption>历史 alpha</caption>
        <caption>窗口与损失比较</caption>
      </box>
    </grid-item>
    <grid-item>
      <box border radius="md" padding={2} align="center" gap={1}>
        **每日估计**
        <caption>最近60日</caption>
        <caption>EWMA对照</caption>
      </box>
    </grid-item>
    <grid-item>
      <box border radius="md" padding={2} align="center" gap={1}>
        **历史验证**
        <caption>全历史回放</caption>
        <caption>分机制诊断</caption>
      </box>
    </grid-item>
  </grid>
  <svg viewBox="0 0 330 35" width="100%" height="35px">
    <path d="M55 0 V14 H165 V32 M165 0 V14 M275 0 V14 H165" fill="none" stroke="currentColor" strokeOpacity=".5" strokeWidth="1.5"/>
    <path d="M161 26 L165 33 L169 26" fill="none" stroke="currentColor" strokeOpacity=".5"/>
  </svg>
  <box border radius="md" padding={3} align="center">
    **每日07:25 ET 冻结**
    <caption>模型合同 · 参数 · 输入快照 · SHA256</caption>
  </box>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  <box background="surface" radius="md" padding={3} align="center">
    **07:30 ET 发布预测**
    <caption>p_up + 五条分位数</caption>
  </box>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  <box border radius="md" padding={3} align="center">
    **收盘后验证**
    <caption>概率评分 · 分位数评分 · 误差归因</caption>
  </box>
  <caption>历史验证用于研究下一版本，不允许修改已经冻结的预测。</caption>
</box>

这里的关键设计理念是：

**历史数据的存储长度、模型参数的估计窗口、每日状态估计窗口、样本外验证窗口，应该是四个独立的概念。**

不能用一个分级采样规则同时解决四个问题。

## E3. 建议的最小对照实验

【工程】不需要引入复杂模型。建议首先冻结三个实验臂。

| 实验臂 | alpha | sigma | 实验目的 |
|---|---|---|---|
| V0-CONTROL | 当前冻结值 | STD60 | 现行基线 |
| V0-DIRECTION-NULL | 0 | STD60 | 判断 alpha 是否提供方向信息 |
| V0-EWMA-SHADOW | 与基线相同 | EWMA 0.94 | 判断动态波动率估计是否改善预测 |

如果未来确实想验证你的原始设计，可以在独立研究中设置第四、第五个实验臂：全日频估计 alpha 与分级抽样估计 alpha。保持损失函数、训练历史范围和 sigma 完全一致，仅改变抽样规则。

不过，我不建议现在就把它们加入生产系统。

### 验证指标

【文献】Gneiting & Raftery（2007），[Strictly Proper Scoring Rules, Prediction, and Estimation](https://doi.org/10.1198/016214506000001437)，为概率预测和预测区间提供了规范的评分依据。<Cite refs={["turn463368search2","turn463368search14"]}/>

| 验证对象 | 首选指标 | 目的 |
|---|---|---|
| p_up | Brier Score | 判断概率预测质量 |
| p_up | Log Loss | 惩罚过度自信的错误 |
| 五条分位数 | Pinball Loss | 判断各分位数质量 |
| p10—p90 | 80%区间覆盖率 | 判断区间校准 |
| p10—p90 | Interval Score | 同时评价覆盖和区间宽度 |
| sigma | QLIKE | 波动率专项对照，须匹配收益口径 |
| 涨跌方向 | Direction Accuracy | 辅助指标，不作为主指标 |

【文献】Patton（2011），[Volatility Forecast Comparison Using Imperfect Volatility Proxies](https://ideas.repec.org/a/eee/econom/v160y2011i1p246-256.html)，讨论了使用不完美波动率代理量评价预测时产生的模型排名问题。没有分钟线时，单日收益平方或残差平方只是噪声很大的波动率代理，QLIKE也不能消除全部测量问题。<Cite refs={["turn463368search13"]}/>

## E4. 最小工程合同

【工程】建议预注册以下字段。这只是设计建议，不代表修改现有 v0 合同。

| 字段 | 冻结要求 |
|---|---|
| `target_id` | H_CLOSE_1 |
| `target_formula` | close(T)/close(T-1)-1 |
| `sampling_frequency` | DAILY |
| `historical_sampling` | FULL |
| `mean_model` | CLIPPED_LAG1 |
| `alpha` | 预注册常数 |
| `mu_clip` | [-0.01, +0.01] |
| `sigma_method` | ROLLING_STD |
| `sigma_window` | 60 |
| `sigma_return_definition` | 明确收益起止时点 |
| `std_ddof` | 1 |
| `missing_policy` | NO_IMPUTATION |
| `data_cutoff` | 07:25 America/New_York |
| `evaluation_protocol_hash` | 冻结评分、样本及晋级规则 |
| `input_snapshot_hash` | 每日原始数据快照校验 |
| `protocol_hash` | 模型合同及冻结参数校验 |

其中，避免前视偏差不能仅靠哈希，还要确保输入数据在当日截止时点已经真实可获得。今天下载的 Yahoo 全历史复权数据，不一定等价于历史各日当时所能获得的数据版本。因此，历史回测与真实每日前瞻记录应分别标注。

## E5. 最容易自欺的三个地方

| 风险 | 典型错误 | 防范措施 |
|---|---|---|
| 样本量幻觉 | 把季度抽样点乘以63，当作63个独立样本 | 分开记录实际样本数、权重有效样本量及时间跨度 |
| 窗口选择过拟合 | 反复调整3/5/10/15/20年分界点，直到回测提升 | 预注册候选模型，使用独立时间留出和前瞻验证 |
| 预测目标偷换 | 波动率预测改善，就宣称涨跌方向预测能力增强 | 分别评价方向、概率校准、分位数和波动率 |

尤其是第三项，在当前 v0 中可以直接通过数学推导证明：固定 alpha 后，改变 sigma 不会改变方向判定。

---

# F. 一句话总述

**对于每天输出一条 p_up 的单日收益预测器，直接混合季度、月、双周、周、日收益是有害的；保持单日标签但稀疏抽样在当前体系中收益未证实，而保留完整日频数据、研究时间衰减权重和多时间尺度特征才是有理论依据的发展方向。**

我建议把这个研究结论沉淀为整个美股预测体系的一条设计原则：

> **历史信息可以衰减，但时间尺度不能混淆；数据可以被赋予不同权重，但不应在没有充分证据的情况下被丢弃。**