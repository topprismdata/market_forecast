# 预测研究层与量化决策层的定位评审

**裁决：APPROVE_WITH_BOUNDARY_CORRECTION（认可分层，但需修正职责边界）。**

## 1. 这个分层是否正确？

【推导】基本正确，与现代预测理论、统计决策理论及主动投资管理体系高度一致。但严格而言，研究层决定的是「应该相信什么、相信多少」，而非直接决定「是否交易」。

<box border radius="lg" padding={3} gap={2}>
  <box background="surface-secondary" radius="md" padding={3}>
    <title size="md">L1 · 预测研究层（你的现有体系）</title>
    <text color="secondary" size="sm">What to believe — 相信什么</text>
    宏观／中观／微观 → 概率预测 → 验证 → 误差归因
    <divider/>
    <caption>输出：概率、分位数、证据强度、研究注意力</caption>
  </box>
  <row justify="center"><icon name="arrow-down" color="secondary" size="lg"/></row>
  <box border radius="md" padding={3}>
    <title size="md">L2 · 决策层（人或量化策略）</title>
    <text color="secondary" size="sm">What to do — 是否行动</text>
    预测分布＋风险偏好＋成本＋约束
    <divider/>
    <caption>输出：行动选择、目标仓位、风险预算</caption>
  </box>
  <row justify="center"><icon name="arrow-down" color="secondary" size="lg"/></row>
  <box border radius="md" padding={3}>
    <title size="md">L3 · 交易执行层</title>
    <text color="secondary" size="sm">How to execute — 如何执行</text>
    订单管理、成交、对冲、滑点控制
    <divider/>
    <caption>输出：实际成交、执行成本、实现收益</caption>
  </box>
</box>

【推导】建议采用上述三层逻辑、两套系统的架构。广义量化交易也包含方向预测；这里的分离属于你的系统职责设计，而非整个量化行业的定义。

## 2. 五项关键文献

| 文献（可核验链接） | 理论支撑 |
|---|---|
| Murphy（1973），[A New Vector Partition of the Probability Score](https://doi.org/10.1175/1520-0450%281973%29012%3C0595%3AANVPOT%3E2.0.CO%3B2) | Brier分解：可靠性、分辨率、不确定性。<Cite refs={["turn778295search0"]}/> |
| Murphy（1993），[What Is a Good Forecast?](https://journals.ametsoc.org/view/journals/wefo/8/2/1520-0434_1993_008_0281_wiagfa_2_0_co_2.xml) | 明确区分预测一致性、预测质量和决策价值。<Cite refs={["turn778295search1"]}/> |
| Leitch & Tanner（1991），[Economic Forecast Evaluation: Profits versus the Conventional Error Measures](https://ideas.repec.org/a/aea/aecrev/v81y1991i3p580-90.html) | 传统预测误差指标与经济价值的关系很弱。<Cite refs={["turn778295search2"]}/> |
| Bajgrowicz & Scaillet（2012），[Technical Trading Revisited](https://doi.org/10.1016/j.jfineco.2012.06.001) | 实证发现，较低交易成本即可抵消所研究技术规则的样本内收益。<Cite refs={["turn209432search0"]}/> |
| Grinold & Kahn（2000），[Active Portfolio Management，第2版](https://www.mheducation.com/highered/mhp/product/active-portfolio-management-quantitative-approach-producing-superior-returns-selecting-superior-returns-controlling-risk.html) | 分别处理收益预测、风险模型、组合构建及交易成本。<Cite refs={["turn209432search11"]}/> |

【文献】其中Murphy（1993）与你的定位最接近，Grinold & Kahn则提供了金融工程层面的对应体系。

## 3. 三个常见漏洞及检测方法

| 漏洞 | 可计算检测方法 |
|---|---|
| 【推导】方向准确不代表盈利 | 同期比较Brier Skill Score与扣费净收益 |
| 【推导】概率校准不代表仓位合理 | 按概率分箱计算实际涨跌幅、条件期望收益及尾部损失 |
| 【工程】仓位和止损产生的收益被误归因于预测 | 固定预测，分别运行等权、动态仓位、动态仓位＋止损对照；同时用无信号基准复测 |

例如，预测上涨概率为70%，平均上涨1%，平均下跌3%，则期望收益为：

\[
0.7\times1\%-0.3\times3\%=-0.2\%
\]

即使概率完全校准，也不代表行动具有正期望价值。

## 4. 六条工程隔离原则

| 隔离项 | 强制约束 |
|---|---|
| 【工程】输出合同 | 研究层只输出冻结概率、分位数及证据等级 |
| 【工程】评价合同 | 研究层报Brier、Pinball、校准；决策层报净收益、回撤、风险 |
| 【工程】版本合同 | `forecast_hash`与`strategy_hash`独立冻结 |
| 【工程】独立账本 | 预测账本与交易账本通过`forecast_id`关联 |
| 【工程】归因合同 | 分别评价预测、仓位、风险控制、执行成本贡献及交互效应 |
| 【工程】漂移检测 | 概率失准、策略退化、成本上升分别告警 |

**禁止利用交易回测结果事后修改已经冻结的预测；允许将其作为未来版本的研究假设。**

## 5. 当前数据条件下的最小量化版本

【工程】建议定位为 `Daily Decision & Risk Engine`（日频决策与风险引擎），而非完整交易系统。

| 能力 | 当前可行性 |
|---|---|
| 目标权重上限、风险预算 | 可研究 |
| 基于日线的波动率与协方差估计 | 可研究 |
| 不交易条件、风险暴露限制 | 可研究 |
| 预注册成本情景模拟 | 可研究 |
| 盘中止损成交、高频执行 | 不可可靠验证 |
| 真实滑点、市场冲击估计 | 数据不足 |

特别注意：07:25生成的预测以昨日收盘为标签起点，但昨日收盘价已经不可成交。因此，**预测收益不等于可实现交易收益**。执行模拟必须使用预测发布后的可成交价格，例如当日开盘价代理，并明确成本假设。

上述仅为架构建议，尚未验证经济收益，也不代表当前v0已经具有方向预测能力。

## 6. 一句话总述

**【总裁决】预测研究体系负责建立可证伪、可校准的市场信念；量化决策体系负责在风险、成本和资金约束下将信念转换为行动；交易执行体系负责实现行动——三者各自验证、独立归因，不能相互冒领能力。**