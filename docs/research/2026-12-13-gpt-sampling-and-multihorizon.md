## B2. 单一常数 alpha 究竟能够学到什么？

【推导】忽略±1%的截断，假设采用均方误差估计，那么：

\[
\hat\alpha=
\frac{\sum_t r_{t-1}r_t}
{\sum_t r_{t-1}^2}
\]

如果使用时间权重，则为：

\[
\hat\alpha_w=
\frac{\sum_t w_t r_{t-1}r_t}
{\sum_t w_t r_{t-1}^2}
\]

这意味着 alpha 本质上只能学习一种关系：昨日收益与今日收益之间的线性预测关系。由于模型没有截距，它也不是通常意义下完整的AR(1)回归。

| alpha | 模型能够表达的机制 |
|---|---|
| α > 0 | 短期动量效应 |
| α = 0 | 不存在方向预测信号 |
| α < 0 | 短期反转效应 |

它无法表达经济周期、货币政策、市场估值、长期趋势或者不同市场状态下的差异化响应。

更重要的是，你的 v0 存在一个非常明确的能力上限：

\[
p_{\rm up}>0.5
\iff \alpha r_{T-1}>0
\]

假设 \(\sigma>0\)，那么：

- sigma 的变化只能改变预测置信程度及分位数宽度。
- alpha 的绝对值只能改变预测幅度和置信程度。
- alpha 的符号决定采用动量还是反转逻辑。
- 只要 alpha 符号不变，预测涨跌方向就不变。

因此，**不存在通过复杂的历史采样结构，让单一 alpha 自动学习长期市场机制的可能。**

### 稀疏采样对 alpha 的估计精度有什么影响？

【推导】假设收益近似白噪声、alpha接近零，在理想独立创新条件下：

\[
\operatorname{SE}(\hat\alpha)\approx\frac{1}{\sqrt{N}}
\]

| 样本范围 | N | alpha 标准误差近似 |
|---|---:|---:|
| 全量日频 | 9,500 | 0.0103 |
| 分级稀疏采样 | 1,366 | 0.0271 |
| 最近3年日频 | 756 | 0.0364 |
| 最近1年日频 | 252 | 0.0630 |
| 最近60日 | 60 | 0.1291 |

在这一简化模型下，你提出的分级抽样会使 alpha 的估计标准误差增加约2.64倍。

这不是实际 alpha 估计结果。金融收益的异方差、序列依赖，以及截断函数都会影响真实估计精度。

【工程】如果一定要测试稀疏抽样，必须保留真正的昨日收益与今日收益配对。不能先把时间序列降采样，再用降采样后的上一条记录充当昨日收益，否则就把单日滞后变成了周、月或季度滞后。

另外，若未来以概率预测的表现为训练目标，应当直接使用包含 clip 的预测函数优化预注册损失，而不能简单把上述未截断OLS估计公式视为完全等价。

## B3. 不可实现，还是可实现但无收益？

【工程】必须分情况裁决。

| 实现方式 | 技术可行性 | 研究裁决 |
|---|---|---|
| 不修改v0，只对3年前数据降采样，而alpha已经固定 | 可实现 | 预测结果完全不变 |
| 修改alpha的历史估计样本 | 可实现 | 收益未验证，存在信息损失 |
| 用混合频率计算60日sigma | 可编码，但统计口径错误 | REJECT |
| 用分级频率学习长期市场机制 | 当前模型没有表达能力 | NOT_APPLICABLE |
| 日频数据加时间权重估计alpha | 可实现 | 可作为独立研究假设 |

准确的结论不是“完全不可实现”，也不是“已证明没有收益”，而是：

**对冻结状态的v0没有作用；对alpha估计可以产生影响，但没有已建立的增益证据；对长期机制学习则缺少相应的模型结构。**

# C. 这个想法在什么条件下才真正有用？

## C1. 适用的模型类别

【工程】当模型存在多个时间尺度的预测对象或状态变量时，低频历史数据才可能发挥实质性作用。

| 模型类别 | 预测目标或估计对象 | 合理时间尺度 | 与v0的区别 |
|---|---|---|---|
| 长期战略资产配置 | 长期期望收益、协方差 | 月、季、年 | 不是单日方向 |
| 季度跨资产信号 | 未来季度收益、资产相对排名 | 月、季 | 标签为季度收益 |
| 低频Regime模型 | 经济或市场状态及转移概率 | 周、月、季 | 估计状态而非单日收益 |
| 低频因子暴露模型 | Beta、因子载荷、风险溢价 | 日、月、季 | 估计长期参数 |
| HAR多尺度波动率模型 | 未来条件波动率 | 日、周、月 | 具有多尺度特征 |
| MIDAS混频模型 | 目标变量对不同频率特征的响应 | 混合频率 | 有明确的跨频率映射函数 |

需要特别强调：即使在这些模型中，你提出的“距今20年以上改用季度、15年以上改用月度”的具体规则，也依然需要验证，不能自动认定为合理。

## C2. 最接近你原始思想的两个成熟模型

### 模型一：HAR-RV

【文献】Corsi（2009），[A Simple Approximate Long-Memory Model of Realized Volatility](https://doi.org/10.1093/jjfinec/nbp001)。

该模型通过日、周、月三个时间尺度的波动率成分预测未来波动率，能够以较简单的模型表达金融波动率的长期持续性。<Cite refs={["turn762726search13"]}/>

典型结构：

\[
RV_{T}=
\beta_0+
\beta_d RV_{T-1}^{(d)}+
\beta_w RV_{T-1}^{(w)}+
\beta_m RV_{T-1}^{(m)}+
\epsilon_T
\]

<card gap={3}>
  <title size="md">HAR：多时间尺度特征，统一预测目标</title>
  <svg viewBox="0 0 340 201" width="100%">
    {#each [{y:10,t:"过去1日",s:"短期波动",n:1},{y:64,t:"过去5日",s:"周度波动",n:5},{y:118,t:"过去22日",s:"月度波动",n:22}] as d}
      <rect x="5" y={d.y} width="127" height="45" rx="6" fill="#64748b" fillOpacity=".1" stroke="#64748b" strokeOpacity=".35"/>
      <text x="15" y={d.y+16} fontSize="11" fontWeight="600" fill="currentColor">{d.t}</text>
      <text x="15" y={d.y+31} fontSize="10" fill="currentColor">{d.s}</text>
      <path d={`M132 ${d.y+22.5} H151 L171 91 H186`} stroke="#64748b" strokeWidth="1.3" fill="none"/>
    {/each}
    <rect x="186" y="66" width="149" height="50" rx="6" fill="#0d9488" fillOpacity=".12" stroke="#0d9488"/>
    <text x="260" y="86" textAnchor="middle" fontSize="11" fontWeight="600" fill="currentColor">统一预测</text>
    <text x="260" y="102" textAnchor="middle" fontSize="11" fill="currentColor">下一日波动率</text>
    <text x="170" y="189" textAnchor="middle" fontSize="10" fill="currentColor">每个预测日均重新构造三个历史尺度的特征</text>
  </svg>
</card>

它和你的想法有相似之处，但有一个本质区别：**HAR改变的是特征的时间尺度，不是训练标签的时间尺度，也不是按历史年龄丢弃数据。**

你的数据没有分钟线，所以不能直接复刻标准的高频已实现波动率HAR-RV。

可以在未来使用日收益平方或OHLC构造波动率代理，开发HAR风格模型，但必须作为新模型验证，不能直接继承原论文的实验结论。

### 模型二：MIDAS

【文献】Ghysels, Santa-Clara & Valkanov（2006），[Predicting Volatility: Getting the Most Out of Return Data Sampled at Different Frequencies](https://doi.org/10.1016/j.jeconom.2005.01.004)。

该论文专门研究如何利用不同频率的数据和参数化权重函数预测波动率。其实证结果发现，预测方程使用约50个日频滞后值，MIDAS在样本外也具有较好的表现。<Cite refs={["turn813292search5","turn813292search0"]}/>

这类模型能够合法地混合频率，是因为其模型结构明确规定了不同频率的输入如何映射到同一预测对象。

如果未来引入月度CPI、季度GDP和日频市场收益，MIDAS会是值得研究的候选架构。

## C3. 多horizon体系应该如何对齐？

【推导】定义统一的预测日 \(T\)，从上一交易日收盘价起算未来 \(h\) 个交易日收益：

\[
Y_{T,h}=
\frac{C_{T+h-1}}{C_{T-1}}-1
\]

于是现有 H_CLOSE_1 不需要改变定义。

| Horizon ID | h | 标签 | 建议非重叠验证步长 |
|---|---:|---|---:|
| H_CLOSE_1 | 1 | 单日累计收益 | 1日 |
| H_CLOSE_5 | 5 | 一周累计收益 | 5日 |
| H_CLOSE_10 | 10 | 双周累计收益 | 10日 |
| H_CLOSE_21 | 21 | 一月累计收益 | 21日 |
| H_CLOSE_63 | 63 | 一季累计收益 | 63日 |

【工程】建议冻结以下五条规则：

1. **原始数据频率统一为日频。** 不可逆地删除历史日线没有必要。
2. **预测标签必须与horizon一致。** 不允许将63日收益作为1日收益标签。
3. **特征可以采用任意已知历史尺度。** 日频预测可以使用过去63日波动率作为一个特征。
4. **预测频率可以独立于horizon。** 可以每天预测未来21日收益，但相邻标签高度重叠。
5. **验证必须处理重叠与前视。** 可以采用非重叠验证，或使用重叠标签并进行适当的依赖修正；训练时尚未完成的标签不得进入估计样本。

这才是一个真正的多时间尺度预测体系。

# D. 可引用的实证研究

【文献】以下将相关研究按照与你的假设的直接相关程度进行区分，而不是简单汇总论文结论。

## D1. 与采样频率、训练窗口直接相关的研究

| 文献 | 实验设计 | 主要结果 | 对你的启示 |
|---|---|---|---|
| Kole等（2017） | 日、周、双周收益预测未来10日VaR | 日频数据表现最好；时间聚合的影响超过若干模型选择因素 | 即使预测周期超过1日，较粗频率也未必更好 |
| Ghysels等（2006） | 比较日频、5分钟数据及不同滞后长度的MIDAS | 参数化混频预测具有样本外优势；约50个日频滞后具有参考价值 | 保留数据，再设计权重与特征 |
| Lyócsa等（2021） | 18个股票市场指数，比较日线OHLC与高频波动率模型 | 高频优势主要出现在较短预测周期；接近22日时多数指数差异不显著 | 预测周期与输入频率需要联合研究 |
| *Analysing the Symmetric GARCH Model*（2025） | 南非股票指数，20种窗口长度，90,000次GARCH拟合 | 100—500日窗口可能不稳定；500—1,000日预测误差趋于平缓；过长窗口可能无法及时反映冲击 | 最佳窗口与模型参数复杂度有关 |
| Inoue等（2017） | 时变参数下窗口选择，美国宏观预测实证 | 数据驱动的窗口选择能够改善部分样本外预测 | 窗口应由预测任务验证，不应凭历史年龄指定 |

原始文献链接：

| 年份 | 可核验出处 |
|---|---|
| 2017 | [Forecasting Value-at-Risk under Temporal and Portfolio Aggregation](https://academic.oup.com/jfec/article-abstract/15/4/649/4056807) <Cite refs={["turn899112search0"]}/> |
| 2006 | [Predicting Volatility: Getting the Most Out of Return Data Sampled at Different Frequencies](https://doi.org/10.1016/j.jeconom.2005.01.004) <Cite refs={["turn813292search5"]}/> |
| 2021 | [Stock Market Volatility Forecasting: Do We Need High-Frequency Data?](https://doi.org/10.1016/j.ijforecast.2020.12.001) <Cite refs={["turn581004search1"]}/> |
| 2025 | [Analysing the Symmetric GARCH Model across Different Sample Sizes](https://doi.org/10.1080/03796205.2024.2439099) <Cite refs={["turn980983search0","turn980983search1"]}/> |
| 2017 | [Rolling Window Selection for Out-of-Sample Forecasting with Time-Varying Parameters](https://doi.org/10.1016/j.jeconom.2016.03.006) <Cite refs={["turn980983search17"]}/> |

其中第一篇 Kole 等人的研究尤其值得阅读，因为它直接比较了日、周、双周数据在同一个预测任务中的表现。不过其目标是10日VaR，而不是你的单日收益概率，不能直接外推。

## D2. 关于收益预测的三篇经典研究

### Welch & Goyal（2008）

[A Comprehensive Look at the Empirical Performance of Equity Premium Prediction](https://doi.org/10.1093/rfs/hhm014)

【文献】研究发现，许多在历史样本内看似有预测力的股权溢价变量，在样本外难以超过简单历史均值基准，并呈现明显的不稳定性。<Cite refs={["turn463513search5","turn463513search1"]}/>

【工程】这对你的体系最大的启示是：不能因为一个采样方案在历史数据上找到更好的alpha，就认为它拥有真实的未来预测力。

### Campbell & Thompson（2008）

[Predicting Excess Stock Returns Out of Sample: Can Anything Beat the Historical Average?](https://doi.org/10.1093/rfs/hhm055)

【文献】对预测系数及预测收益施加合理约束后，一些预测回归能够获得小幅但具有经济意义的样本外解释力。<Cite refs={["turn762726search5"]}/>

【工程】合理约束、低复杂度模型与严格样本外检验具有价值。这支持你的v0采用简单模型作为基准，但不证明你当前的±1%截断或具体alpha已经是最优。

上述两篇论文主要研究月度、年度等尺度的超额收益预测，不能作为日频方向预测的直接实证。

### Poon & Granger（2003）

[Forecasting Volatility in Financial Markets: A Review](https://doi.org/10.1257/002205103765762743)

【文献】该综述比较了93篇波动率预测研究，并讨论数据频率、波动率测量、极端值和预测评价方法等问题。<Cite refs={["turn762726search0"]}/>

【工程】在比较sigma估计器时，应首先建立统一的预测对象、波动率代理和损失函数。不能拿不同时间尺度的标准差直接比较准确性。

## D3. 两篇重要的方法论补充

| 文献 | 对本项目的价值 |
|---|---|
| Drost & Nijman（1993），[Temporal Aggregation of GARCH Processes](https://ideas.repec.org/a/ecm/emetrp/v61y1993i4p909-27.html) | 从数学上说明时间聚合后的GARCH参数与原高频模型之间存在特定关系，而不是简单等价。<Cite refs={["turn980983search2"]}/> |
| Patton（2011），[Volatility Forecast Comparison Using Imperfect Volatility Proxies](https://www.sciencedirect.com/science/article/pii/S030440761000076X) | 说明使用带噪声的波动率代理比较预测模型时，损失函数选择可能影响模型排名，为QLIKE等方法提供理论依据。<Cite refs={["turn762726search7","turn762726search16"]}/> |

**文献证据边界：** 本次检索没有找到完全复刻你的五级历史年龄采样方案，并以每日单资产 \(p_{\rm up}\) 和五分位数作为共同预测目标的直接实证论文。现有证据支持拒绝不加转换的频率混合，支持研究时间降权与多窗口，但不能证明你的稀疏抽样方案在所有情况下都会恶化样本外表现。

# E. 结论与建议

## E1. 是否应该进入现有体系？

**不应该进入v0生产预测路径。**

<card gap={3}>
  <title size="lg">设计准入评审</title>
  <caption>针对当前 H_CLOSE_1 预测合同</caption>
  {#each [{name:"历史数据相关性衰减的研究思想",status:"APPROVE",c:"success"},{name:"按历史年龄改变收益标签尺度",status:"REJECT",c:"danger"},{name:"按历史年龄稀疏抽取日频标签",status:"HOLD",c:"warning"},{name:"单一日频滚动窗口",status:"APPROVE",c:"success"},{name:"EWMA独立对照",status:"APPROVE",c:"success"},{name:"多尺度特征研究",status:"DEFERRED",c:"secondary"},{name:"多horizon预测体系",status:"DEFERRED",c:"secondary"}] as d}
    <row align="center">
      <text size="sm">{d.name}</text>
      <spacer/>
      <text size="xs" color={d.c} weight="medium">{d.status}</text>
    </row>
    <divider color="subtle"/>
  {/each}
</card>

## E2. 最接近你需求的替代方案

【工程】我建议采取一个双层结构：原始数据层保持完整，参数估计层根据实验结果决定使用多少历史信息。

<card gap={2}>
  <svg viewBox="0 0 340 326" width="100%">
    <rect x="35" y="6" width="270" height="43" rx="7" fill="#64748b" fillOpacity=".1" stroke="#64748b" strokeOpacity=".5"/>
    <text x="170" y="24" textAnchor="middle" fontSize="12" fontWeight="600" fill="currentColor">完整日频历史数据</text>
    <text x="170" y="39" textAnchor="middle" fontSize="10" fill="currentColor">9,500个交易日 · 不填充 · 不降采样</text>
    <path d="M170 49 V61 H83 V73 M170 61 H257 V73" stroke="#64748b" fill="none" strokeWidth="1.5"/>
    <rect x="6" y="73" width="155" height="70" rx="7" fill="#64748b" fillOpacity=".08" stroke="#64748b" strokeOpacity=".5"/>
    <text x="83" y="91" textAnchor="middle" fontSize="11" fontWeight="600" fill="currentColor">生产基线 v0</text>
    <text x="83" y="109" textAnchor="middle" fontSize="11" fill="currentColor">σ：60日等权</text>
    <text x="83" y="126" textAnchor="middle" fontSize="11" fill="currentColor">α：冻结常数</text>
    <rect x="179" y="73" width="155" height="70" rx="7" fill="#0d9488" fillOpacity=".08" stroke="#0d9488" strokeOpacity=".65"/>
    <text x="256" y="91" textAnchor="middle" fontSize="11" fontWeight="600" fill="currentColor">独立影子模型</text>
    <text x="256" y="109" textAnchor="middle" fontSize="11" fill="currentColor">σ：EWMA 0.94</text>
    <text x="256" y="126" textAnchor="middle" fontSize="11" fill="currentColor">α：同一冻结常数</text>
    <path d="M83 143 V156 H170 M257 143 V156 H170 V169" stroke="#64748b" strokeWidth="1.5" fill="none"/>
    <rect x="35" y="169" width="270" height="41" rx="7" fill="#64748b" fillOpacity=".08" stroke="#64748b" strokeOpacity=".5"/>
    <text x="170" y="185" textAnchor="middle" fontSize="11" fontWeight="600" fill="currentColor">07:25 ET 前冻结</text>
    <text x="170" y="201" textAnchor="middle" fontSize="10" fill="currentColor">输入快照 · 配置 · 预测产物哈希</text>
    <path d="M170 210 V227" stroke="#64748b" strokeWidth="1.5"/>
    <rect x="35" y="227" width="270" height="41" rx="7" fill="#64748b" fillOpacity=".08" stroke="#64748b" strokeOpacity=".5"/>
    <text x="170" y="243" textAnchor="middle" fontSize="11" fontWeight="600" fill="currentColor">收盘后统一评分</text>
    <text x="170" y="259" textAnchor="middle" fontSize="10" fill="currentColor">同一资产 · 同一日期 · 同一标签</text>
    <path d="M170 268 V283" stroke="#64748b" strokeWidth="1.5"/>
    <rect x="35" y="283" width="270" height="36" rx="7" fill="#0d9488" fillOpacity=".08" stroke="#0d9488" strokeOpacity=".6"/>
    <text x="170" y="305" textAnchor="middle" fontSize="11" fontWeight="600" fill="currentColor">独立评审 → 决定未来版本是否升级</text>
  </svg>
</card>

### 第一阶段：只研究 sigma

【工程】保持所有其他变量不变。

| 实验臂 | Sigma方法 | Alpha | 角色 |
|---|---|---|---|
| S0 | 60日等权 | 当前冻结值 | 主基线 |
| S1 | EWMA λ=0.94 | 同S0 | 主要挑战者 |
| S2 | 252日等权 | 同S0 | 长窗口诊断 |
| S3 | 756日等权 | 同S0 | 超长窗口诊断 |

S2、S3的目的是直接检验你的长期历史信息假设，而不是立即增加生产模型数量。

不同时优化alpha，避免无法归因。

### 第二阶段：只研究 alpha

【工程】固定sigma方法，再独立比较alpha。

| 实验臂 | Alpha方法 | 目的 |
|---|---|---|
| A0 | α=0 | 无方向信号基准 |
| A1 | 当前冻结alpha | 当前预测器 |
| A2 | 全量历史日频估计 | 检验长期稳定关系 |
| A3 | 最近3年日频估计 | 检验近端相关性 |
| A4 | 全量日频时间降权估计 | 检验你的核心思想 |

A4可以采用：

\[
w_t=2^{-\operatorname{age}(t)/H}
\]

其中 \(H\) 为按交易日计算的权重半衰期，是唯一新增的时间权重超参数。

在独立的开发集选择后，冻结一个 \(H\)，不允许每日根据近期结果重新选择。

### 第三阶段：验证是否有真正的预测增益

【文献】Gneiting & Raftery（2007），[Strictly Proper Scoring Rules, Prediction, and Estimation](https://doi.org/10.1198/016214506000001437)。

概率预测应使用能够鼓励真实概率分布表达的适当评分规则。<Cite refs={["turn581004search3","turn581004search16"]}/>

【工程】与你的输出对应的指标如下：

| 预测对象 | 主要评价指标 | 作用 |
|---|---|---|
| p_up | Brier Score | 概率预测准确性 |
| p_up | Log Loss | 惩罚过度自信 |
| p_up | Reliability Curve | 检验概率校准 |
| 五条分位数 | Mean Pinball Loss | 检验分位数预测 |
| p10—p90区间 | Interval Score | 同时考核覆盖率和宽度 |
| sigma | QLIKE | 辅助检查波动率预测 |
| 涨跌方向 | Directional Accuracy | 辅助诊断，不作为唯一指标 |

特别是 QLIKE：只有当用于评价的平方收益或残差平方是目标条件方差的适当代理时，才能援引其对噪声代理的稳健性。没有分钟线，不应将单日收益平方称为精确的真实波动率。

对于你的模型，Brier Score和平均Pinball Loss比单纯方向命中率更加重要。因为sigma变化并不改变预测方向，却会改变概率和分位数质量。

## E3. 最小工程实现

虽然不批准原分级采样方案，我建议把以下最小结构加入未来研究协议。

### 数据与实验记录

【工程】

| 表 | 核心字段 |
|---|---|
| `daily_observation` | asset_id、session_date、OHLC、source_snapshot_hash、available_at |
| `experiment_registry` | experiment_id、model_id、horizon、sigma_method、window、alpha、loss_id、train_end、protocol_hash |
| `forecast_ledger` | asset_id、target_date、issued_at、p_up、五分位数、input_hash、model_hash、forecast_hash |
| `outcome_ledger` | asset_id、target_date、realized_return、observed_at、outcome_hash |
| `evaluation_ledger` | forecast_id、outcome_id、各评分、evaluation_version |

约束：

- 每个资产、日期、模型版本、horizon仅允许一条正式预测。
- 生产模型与影子模型分别记录，不覆盖原预测。
- 07:25 ET之前冻结输入、预测参数及预测产物。
- 历史回放时，所有输入只能来自相应历史截止时点之前。
- 缺失交易日不填充，也不能把跨越缺失交易日的多日收益误标成单日收益。
- Yahoo历史快照如果没有当时保存的版本，不得声称已完全证明历史数据在当时可用且未被事后修订。
- 哈希验证之外，还应有可信时间戳或追加式外部记录，因为哈希本身不能证明文件在某个时间之前已经存在。

### 最容易自欺的三个点

| 风险 | 表面结果 | 实际问题 |
|---|---|---|
| 频率混淆 | 季度数据提高预测稳定性 | 平滑了标签，改变了预测任务 |
| 事后选择窗口 | 找到了最佳历史深度 | 使用了验证集信息选择超参数 |
| 混合归因 | 新模型整体评分更好 | 同时修改sigma、alpha、样本，无法识别增益来源 |

这三个风险应当成为正式实验的否决条件。

## E4. 研究优先级

我认为，你现在最值得研究的不是采样密度，而是以下四个问题。

| 优先级 | 研究问题 | 当前状态 |
|---|---|---|
| P0 | sigma与H_CLOSE_1的收益口径是否一致？ | 待核查 |
| P1 | 当前alpha是否真的优于α=0？ | 待验证 |
| P2 | EWMA是否优于60日等权？ | 待验证 |
| P3 | alpha的时间降权是否优于固定窗口？ | 待验证 |
| P4 | 是否需要HAR/MIDAS多尺度模型？ | 后续研究 |
| P5 | 多horizon预测体系 | 后续研究 |

这里没有使用你的9,500条原始数据执行真实回测；所有数值示例均为明确假设下的数学推导，优先级和实验臂是本次评审提出的设计建议，不是已经冻结的合同。

# F. 一句话总述

**【总裁决】对于每天输出一条p_up及五分位数的日频预测器，直接混合季度、月、双周、周和日收益标签是有害的，按历史年龄稀疏抽取日频样本则增益未证且通常损失信息；正确的研究方向是保留统一日频标签，以时间降权、窗口选择和未来的多尺度特征模型控制历史信息的影响。**

你原始想法中真正值得保留的研究命题，可以重新定义为：

> **历史信息的预测价值具有时间依赖性，如何在保持预测目标不变的前提下，最优地利用不同历史深度的信息？**

这个命题有充分的学术研究基础，也值得成为整个预测体系的一个长期研究方向。