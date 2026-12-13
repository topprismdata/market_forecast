我会把现有的历史冲击引擎与新增预测层分开设计，重点核查预测评分、时间边界、归因可证伪性和统计检验所需的样本量，并给出可以直接建仓实施的规范。







# 美股每日预测、验证与自改进研究体系

**Daily Forecast Verification & Learning Framework（DFVL）**

## 核心研究结论

你现在要做的，不只是给原有的历史事件分析引擎增加一个预测功能，而是建立一个能够**持续产生预测、检验预测能力、识别能力边界、积累可验证知识的量化研究系统**。

现有引擎最有价值的地方，是已经建立了历史证据的使用纪律。但从历史描述迈向未来预测，需要跨越一个重要的方法论边界：

**历史可比事件的收益分布，不等于当前事件未来收益的预测分布。历史事件的可比性成立，也不等于它具有样本外预测能力。**

因此，我建议保留原有引擎的全部冻结纪律，将预测作为一个独立的上层系统，而不是直接把原来的描述性判词改写成预测性判词。

<box border radius="xl" padding={3} gap={2}>
  <svg viewBox="0 0 340 425" width="100%">
    <rect x="36" y="8" width="268" height="49" rx="7" fill="#64748b" fillOpacity=".11" stroke="#64748b"/>
    <g fill="currentColor" textAnchor="middle">
      <text x="170" y="28" fontSize="12" fontWeight="600">Point-in-Time 信息集</text>
      <text x="170" y="44" fontSize="10">宏观 · 新闻 · 行情 · 市场状态</text>
    </g>
    <path d="M170 57 V71" stroke="currentColor" opacity=".5"/>
    <path d="M166 67 L170 72 L174 67" fill="none" stroke="currentColor" opacity=".5"/>
    <rect x="36" y="73" width="268" height="49" rx="7" fill="#64748b" fillOpacity=".11" stroke="#64748b"/>
    <g fill="currentColor" textAnchor="middle">
      <text x="170" y="93" fontSize="12" fontWeight="600">历史冲击证据引擎（已有）</text>
      <text x="170" y="109" fontSize="10">Episode · 可比性门 · IQR · 样本边界</text>
    </g>
    <path d="M170 122 V138" stroke="currentColor" opacity=".5"/>
    <rect x="36" y="138" width="268" height="51" rx="7" fill="#2563eb" fillOpacity=".09" stroke="#2563eb"/>
    <g fill="currentColor" textAnchor="middle">
      <text x="170" y="158" fontSize="12" fontWeight="600">07:30 ET · 概率预测引擎（新增）</text>
      <text x="170" y="175" fontSize="10">市场 → 板块 → 个股</text>
    </g>
    <path d="M170 189 V204" stroke="currentColor" opacity=".5"/>
    <rect x="36" y="204" width="268" height="43" rx="7" fill="#2563eb" fillOpacity=".09" stroke="#2563eb"/>
    <g fill="currentColor" textAnchor="middle">
      <text x="170" y="222" fontSize="12" fontWeight="600">不可变预测账本 + 知识图谱</text>
      <text x="170" y="237" fontSize="10">预测、证据、版本、预注册哈希</text>
    </g>
    <path d="M170 247 V262" stroke="currentColor" opacity=".5"/>
    <rect x="36" y="262" width="268" height="43" rx="7" fill="#64748b" fillOpacity=".11" stroke="#64748b"/>
    <g fill="currentColor" textAnchor="middle">
      <text x="170" y="280" fontSize="12" fontWeight="600">收盘后验证与误差诊断</text>
      <text x="170" y="295" fontSize="10">实际收益 · 评分 · 基线 · 归因</text>
    </g>
    <path d="M170 305 V320" stroke="currentColor" opacity=".5"/>
    <rect x="36" y="320" width="268" height="43" rx="7" fill="#64748b" fillOpacity=".11" stroke="#64748b"/>
    <g fill="currentColor" textAnchor="middle">
      <text x="170" y="338" fontSize="12" fontWeight="600">经验假设库 + Champion / Challenger</text>
      <text x="170" y="353" fontSize="10">每日发现问题，但不每日修改模型</text>
    </g>
    <path d="M170 363 V377" stroke="currentColor" opacity=".5"/>
    <rect x="36" y="377" width="268" height="40" rx="7" fill="#16a34a" fillOpacity=".08" stroke="#16a34a"/>
    <g fill="currentColor" textAnchor="middle">
      <text x="170" y="394" fontSize="12" fontWeight="600">样本外验证与版本升级门禁</text>
      <text x="170" y="408" fontSize="10">效应量 · 显著性 · 数据质量 · 独立复核</text>
    </g>
    <path d="M304 396 H326 V163 H306" fill="none" stroke="#16a34a" strokeDasharray="4 3" strokeWidth="1.3"/>
    <path d="M310 159 L305 163 L310 167" fill="none" stroke="#16a34a"/>
    <text x="320" y="280" fill="#16a34a" fontSize="9" textAnchor="middle" transform="rotate(-90 320 280)">仅通过升级门禁后反馈</text>
  </svg>
  <caption>图 1：预测系统与历史证据系统分离，验证与学习通过受控门禁闭环。</caption>
</box>

全文使用以下标记区分证据性质：

- **【文献】**：有学术论文、监管文件或正式方法规范支撑。
- **【工程】**：针对你的系统提出的可实施设计，不代表行业公认标准。
- **【推导】**：根据明确数学假设计算的结果，不代表实测市场表现。

# A. 方法论骨架

## A1. 十条研究原则

| # | 原则 | 文献及依据 |
|---|---|---|
| 01 | **先冻结预测，再观测结果**：预测目标、信息截止时间、评价指标和修改规则必须预注册。 | 【文献】[OSF Preregistration](https://help.osf.io/article/330-create-a-preregistration)，通过带时间戳的只读注册减少事后假设重构。 |
| 02 | **概率预测优先于方向判断**：输出上涨概率及收益分布，而不只输出涨跌。 | 【文献】Gneiting & Raftery, 2007，[Proper Scoring Rules](https://doi.org/10.1198/016214506000001437)。 |
| 03 | **预测能力与概率校准必须分别验证**：方向正确不代表概率估计可靠。 | 【文献】Gneiting et al., 2007，[Calibration and Sharpness](https://doi.org/10.1111/j.1467-9868.2007.00587.x)。 |
| 04 | **严格遵守 Point-in-Time**：只有预测时实际能够取得的信息才允许进入模型。 | 【文献/规范】[ALFRED Real-Time Periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html)，提供宏观数据历史版本查询。 |
| 05 | **按照交易所日历定义预测窗口**：禁止将自然日、交易日、提前收盘日混为一谈。 | 【规范】[NYSE Trading Information](https://www.nyse.com/trade/trading-information)、[Nasdaq Market Schedule](https://www.nasdaq.com/market-activity/stock-market-holiday-schedule)。 |
| 06 | **大盘、板块、个股不是独立预测对象**：需要显式建模共同因子及特异性残差。 | 【文献】Fama & French, 1993，[Common Risk Factors](https://doi.org/10.1016/0304-405X(93)90023-5)。 |
| 07 | **预测层级需要保持结构一致性**：对于具有真实聚合关系的序列，可采用预测协调方法。 | 【文献】Wickramasuriya et al., 2019，[MinT Forecast Reconciliation](https://doi.org/10.1080/01621459.2018.1448825)。 |
| 08 | **必须采用样本外滚动评价**：不能随机切分金融时间序列后宣称具有真实预测能力。 | 【文献】[Forecasting: Principles and Practice](https://otexts.com/fpp3/tscv.html)，Rolling Forecast Origin。 |
| 09 | **预测必须与简单基线竞争**：复杂模型只有在样本外持续超越基线才有增值证据。 | 【文献】Welch & Goyal, 2008，[Equity Premium Prediction](https://doi.org/10.1093/rfs/hhm014)；2024 年[扩展复审](https://doi.org/10.1093/rfs/hhae044)。 |
| 10 | **研究发现与确认性检验必须分离**：每日发现的规律不能在发现该规律的同一批数据上获得确认。 | 【文献】Bailey et al., 2017，[The Probability of Backtest Overfitting](https://escholarship.org/uc/item/4w1110bb)。 |

其中，第 9 条尤其重要。Welch 和 Goyal 的研究发现，大量金融预测变量在样本外表现不佳、稳定性不足。2024 年的扩展研究又重新审查了后续论文中的预测变量。这些研究并不是针对你的日内预测任务，但足以说明为什么复杂度本身不能作为预测能力的证据。<Cite refs={["turn153252search5","turn153252search20"]}/>

---

## A2. 首先冻结预测目标

这是整个系统第一个需要解决的问题。

07:30 ET 发出的预测，究竟是预测今日相对昨日的收盘收益，还是预测今日开盘后的收益？

| 目标 | 公式 | 研究用途 |
|---|---|---|
| Close-to-Close | \(C_t/C_{t-1}-1\) | 预测当日整体涨跌 |
| Open-to-Close | \(C_t/O_t-1\) | 预测正常交易时段表现 |
| Overnight Gap | \(O_t/C_{t-1}-1\) | 预测开盘跳空 |
| Relative Return | \(r_{i,t}-\beta_i r_{m,t}\) | 预测超越共同市场因子的部分 |
| Close-to-Cutoff | \(C_t/P_{07:30}-1\) | 预测发报之后的价格变化，要求可靠盘前报价 |

**【工程】建议 V0.1 的主目标采用 Close-to-Close，辅助目标采用 Open-to-Close 和 Overnight Gap。**

原因是你已有日线数据资产，实施成本最低；同时，拆分隔夜和日内收益可以避免把已经反映在盘前价格中的变化误认为预测能力。

需要注意，两部分收益的精确关系是：

\[
1+r_{CC}=(1+r_{ON})(1+r_{OC})
\]

如果采用对数收益，则可以直接相加。

未来取得可靠的盘前行情授权后，再增加 Close-to-Cutoff 目标。不同目标不得共用同一成绩单。

---

## A3. 预测输出规范

一句自然语言预测可以保留，但不能将其作为唯一预测记录。

<card gap={3}>
  <caption>模拟预测记录 · 非真实市场预测</caption>
  <row align="center">
    <title size="lg">SPX</title>
    <spacer/>
    <text color="secondary" size="sm">07:30 ET · H0_CLOSE</text>
  </row>
  <grid columns={2}>
    <grid-item>
      <caption>上涨概率</caption>
      <title size="2xl" color="success" tabularNums={true}>58%</title>
    </grid-item>
    <grid-item>
      <caption>预期收益</caption>
      <title size="2xl" tabularNums={true}>+0.18%</title>
    </grid-item>
  </grid>
  <box gap={1}>
    <row>
      <caption>上涨 58%</caption>
      <spacer/>
      <caption>非上涨 42%</caption>
    </row>
    <box height={12} radius="full" direction="row" clip={true} gap={0}>
      <box background="#45996b" width="58%"/>
      <box background="#94a3b8" flex={1}/>
    </box>
  </box>
  <svg viewBox="0 0 320 113" width="100%">
    <rect x="40" y="16" width="248" height="30" rx="4" fill="#64748b" opacity=".12"/>
    <rect x="113" y="16" width="106" height="30" rx="3" fill="#64748b" opacity=".24"/>
    <line x1="22" y1="66" x2="304" y2="66" stroke="currentColor" opacity=".35"/>
    <line x1="151" y1="8" x2="151" y2="71" stroke="currentColor" strokeDasharray="3 3" opacity=".55"/>
    <line x1="167" y1="12" x2="167" y2="51" stroke="#45996b" strokeWidth="2.5"/>
    <circle cx="167" cy="31" r="4" fill="#45996b"/>
    {#each [{x:40,t:"−1.2%"},{x:113,t:"−0.4%"},{x:151,t:"0"},{x:219,t:"+0.7%"},{x:288,t:"+1.4%"}] as a}
      <line x1={a.x} x2={a.x} y1="63" y2="70" stroke="currentColor" opacity=".6"/>
      <text x={a.x} y="84" fontSize="10" fill="currentColor" textAnchor="middle">{a.t}</text>
    {/each}
    <text x="160" y="104" fontSize="10" fill="currentColor" textAnchor="middle">预测收益分布：外层80%区间，内层50%区间</text>
  </svg>
  <divider/>
  <text size="sm">研究模型倾向小幅上涨，但预测区间跨越零点，方向不确定性仍然较高；历史冲击证据及待公布宏观数据均已记录。</text>
  <caption>概率、期望值和区间均为演示数据，不代表已经验证的模型能力。</caption>
</card>

底层结构化字段：

| 字段 | 含义 |
|---|---|
| `p_up` | \(P(r>0)\) |
| `expected_return` | 预测期望收益 |
| `q10/q25/q50/q75/q90` | 预测分位数 |
| `distribution_ref` | 完整预测分布或模拟样本引用 |
| `target_id` | 预测目标及收益定义 |
| `evidence_grade` | 历史证据质量 |
| `calibration_status` | 概率校准验证状态 |
| `uncertainty_flags` | 已知不确定性 |
| `forecast_text` | 自动生成的一句话预测 |
| `prediction_status` | MODEL / BASELINE_ONLY / ABSTAIN |

特别需要区分三种概念：

- **预测概率**：模型认为某事件发生的概率。
- **证据质量**：当前历史资料及可比性是否充分。
- **校准状态**：模型长期输出的概率是否与实际频率一致。

三者不能合并成一个所谓的“AI 置信度”。

---

## A4. 预测评分体系

【文献】严格适当评分规则能够鼓励预测者如实表达其概率分布，而不是通过随意提高或压低置信度获得虚假优势。<Cite refs={["turn598180search25","turn532152search22"]}/>

设 \(y_t=1\) 表示实际上涨，否则为 0；预测上涨概率为 \(p_t\)。

| 指标 | 公式 | 角色 |
|---|---|---|
| Brier Score | \(\frac1N\sum(p_t-y_t)^2\) | **主指标** |
| Log Loss | \(-\frac1N\sum[y_t\ln p_t+(1-y_t)\ln(1-p_t)]\) | 高置信错误惩罚 |
| Direction Accuracy | \(\frac1N\sum\mathbf1(\hat y_t=y_t)\) | 辅助方向准确率 |
| MAE | \(\frac1N\sum|r_t-\hat r_t|\) | 点预测误差 |
| RMSE | \(\sqrt{\frac1N\sum(r_t-\hat r_t)^2}\) | 大误差敏感指标 |
| CRPS | 见下式 | 完整分布评价 |
| Interval Coverage | 实际值进入区间的比例 | 区间校准 |
| Interval Width | 预测区间平均宽度 | 预测信息量辅助指标 |

CRPS：

\[
CRPS(F,y)=\int_{-\infty}^{+\infty}
\left(F(z)-\mathbf1\{y\le z\}\right)^2 dz
\]

V0.1 建议将 Brier Score 冻结为主要确认性指标，其余作为诊断指标；Log Loss 使用事前冻结的概率范围，例如 `[0.01, 0.99]`，并记录原始输出和最终概率。

### 为什么方向准确率不能作为主要指标？

{@body const [prob,setProb]=DIL.useState(70)}
{@body const [up,setUp]=DIL.useState("up")}
{@body const p=prob/100}
{@body const y=up==="up"?1:0}
<card gap={3}>
  <title>概率预测评分模拟器</title>
  <row align="center">
    <text color="secondary" size="sm">预测上涨概率</text>
    <spacer/>
    <title size="xl" tabularNums={true}>{prob}%</title>
  </row>
  <slider min={1} max={99} step={1} value={prob} onChange={setProb} marks={[{"value":1,"label":"1%"},{"value":50,"label":"50%"},{"value":99,"label":"99%"}]}/>
  <segmented-control value={up} onChange={setUp} options={[{"label":"实际上涨","value":"up"},{"label":"实际未上涨","value":"down"}]}/>
  <divider/>
  <grid columns={3}>
    <grid-item>
      <caption>Brier Score</caption>
      <title size="xl" tabularNums={true}>{((p-y)**2).toFixed(4)}</title>
    </grid-item>
    <grid-item>
      <caption>Log Loss</caption>
      <title size="xl" tabularNums={true}>{(-Math.log(y?p:1-p)).toFixed(4)}</title>
    </grid-item>
    <grid-item>
      <caption>方向命中</caption>
      <title size="xl" color={(p>0.5?1:0)===y?"success":"danger"}>{(p>0.5?1:0)===y?"正确":"错误"}</title>
    </grid-item>
  </grid>
  <box gap={1}>
    <row>
      <caption>模型 Brier 损失</caption>
      <spacer/>
      <caption>{((p-y)**2).toFixed(3)}</caption>
    </row>
    <box background="surface-tertiary" height={9} radius="full" clip={true}>
      <box background="#64748b" height={9} width={`${100*(p-y)**2}%`} radius="full"/>
    </box>
    <row>
      <caption>50% 概率基线损失</caption>
      <spacer/>
      <caption>0.250</caption>
    </row>
    <box background="surface-tertiary" height={9} radius="full" clip={true}>
      <box background="#94a3b8" height={9} width="25%" radius="full"/>
    </box>
  </box>
  <caption>调整概率和实际结果，可以看到概率过度自信造成的损失。评分越低越好。</caption>
</card>

预测上涨概率为 51% 和 99%，如果实际下跌，两者方向准确率均为零，但错误性质完全不同。

长期研究需要能够惩罚第二种情况，而不是只统计猜对了多少次。

### 概率校准

<card gap={2}>
  <title>Calibration Curve（示意）</title>
  <svg viewBox="0 0 330 255" width="100%">
    {#each [0,0.2,0.4,0.6,0.8,1] as v}
      <line x1="45" x2="305" y1={210-190*v} y2={210-190*v} stroke="currentColor" opacity=".09"/>
      <text x="35" y={214-190*v} textAnchor="end" fontSize="10" fill="currentColor">{Math.round(v*100)}%</text>
      <text x={45+260*v} y="225" textAnchor="middle" fontSize="10" fill="currentColor">{Math.round(v*100)}%</text>
    {/each}
    <line x1="45" x2="305" y1="210" y2="20" stroke="#94a3b8" strokeDasharray="5 4" strokeWidth="1.8"/>
    <path d="M71 179.6 L123 147.3 L175 120.7 L227 99.8 L279 84.6" stroke="#d97706" strokeWidth="2.4" fill="none"/>
    {#each [[71,179.6],[123,147.3],[175,120.7],[227,99.8],[279,84.6]] as q}
      <circle cx={q[0]} cy={q[1]} r="4.2" fill="#d97706"/>
    {/each}
    <path d="M45 20 V210 H305" fill="none" stroke="currentColor" opacity=".6"/>
    <text x="176" y="246" textAnchor="middle" fill="currentColor" fontSize="11">预测上涨概率</text>
    <text x="12" y="115" transform="rotate(-90 12 115)" textAnchor="middle" fill="currentColor" fontSize="11">实际上涨频率</text>
  </svg>
  <row justify="center" gap={4}>
    <row gap={1}><box size="10px" background="#94a3b8" radius="sm"/><caption>理想校准</caption></row>
    <row gap={1}><box size="10px" background="#d97706" radius="sm"/><caption>示意模型</caption></row>
  </row>
  <caption>例如，模型长期预测90%上涨的样本，实际仅约66%上涨，意味着模型过度自信。</caption>
</card>

【工程】初期采用五个固定概率分箱，单箱不足 30 个有效观测时标记 `INSUFFICIENT_SAMPLE`。即使超过 30 个观测，也应提供不确定性区间，并考虑时间和资产之间的依赖性。

不应因为十几次预测的校准曲线不理想就立即做概率校准训练。

---

## A5. 07:30 ET 信息边界

这个时间点存在非常值得关注的研究价值：**大量重要信息恰好在预测发出之后才公布。**

BLS 的主要经济指标通常在 08:30 ET 发布，EIA 的周度石油报告一般在周三 10:30 ET 发布，均晚于你的预测截止时间。<Cite refs={["turn759361search3","turn542775search2"]}/>

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 330 155" width="100%">
    <rect x="12" y="48" width="63" height="25" rx="3" fill="#16a34a" opacity=".16"/>
    <rect x="75" y="48" width="243" height="25" rx="3" fill="#d97706" opacity=".12"/>
    <line x1="12" x2="318" y1="61" y2="61" stroke="currentColor" opacity=".4"/>
    {#each [{x:75,a:"07:30",b:"预测冻结",top:true},{x:103,a:"08:30",b:"宏观公布",top:false},{x:131,a:"09:30",b:"开盘",top:true},{x:159,a:"10:30",b:"EIA示例",top:false},{x:270,a:"14:30",b:"盘中事件",top:true},{x:312,a:"16:00",b:"收盘",top:false}] as m}
      <line x1={m.x} x2={m.x} y1={m.top?34:62} y2={m.top?61:91} stroke={m.x===75?"#16a34a":"currentColor"} opacity=".7"/>
      <circle cx={m.x} cy="61" r={m.x===75?5:3} fill={m.x===75?"#16a34a":"#64748b"}/>
      <text x={m.x} y={m.top?17:104} textAnchor="middle" fontSize="11" fontWeight="600" fill="currentColor">{m.a}</text>
      <text x={m.x} y={m.top?29:117} textAnchor="middle" fontSize="9" fill="currentColor">{m.b}</text>
    {/each}
    <text x="42" y="140" textAnchor="middle" fontSize="10" fill="#16a34a">可用信息</text>
    <text x="195" y="140" textAnchor="middle" fontSize="10" fill="#b7791f">预测之后发生的信息：只允许用于结果诊断</text>
  </svg>
  <caption>正常交易日示意；具体事件时间和收盘时间由交易日历及官方发布日程决定。</caption>
</box>

【工程】需要同时记录以下时间：

| 时间字段 | 定义 |
|---|---|
| `event_time` | 事件实际发生时间 |
| `published_at` | 来源正式发布时间 |
| `first_seen_at` | 系统首次取得该信息的时间 |
| `available_at` | 该版本数据可供模型使用的时间 |
| `cutoff_at` | 预测信息截止时间 |
| `committed_at` | 预测账本实际提交时间 |
| `horizon_end_at` | 预测结果观察窗口结束时间 |

关键准入条件：

\[
\max(published\_at,available\_at,first\_seen\_at)
\le cutoff\_at
\]

预测本身也必须在约定的 07:30 前完成提交。因此，可在 07:25 冻结输入，预留五分钟完成计算与提交，明确记录这一信息延迟。

对于 08:30 尚未公布的 CPI，允许使用：

- 已知发布时间；
- 当时已取得的市场预期；
- 历史 surprise 分布；
- 事前定义的条件情景。

不允许使用实际公布值、发布后的新闻解释或者修订后的共识数据。

如果以后增加 08:35 更新预测，它必须是新的 `forecast_origin`，不能覆盖 07:30 原记录。

时区全部采用 `America/New_York` 配合 UTC 存储。北京时间对应冬令时 20:30、夏令时 19:30，不能写死北京时间执行。

---

## A6. 多资产预测架构

第一版采用固定核心研究池。

| 层级 | 资产 | 数量 |
|---|---|---:|
| L1 市场 | SPX、NDX | 2 |
| L2 板块 | XLK、XLF、XLE、XLV、XLY、XLP、XLI、XLB、XLU、XLRE、XLC | 11 |
| L3 个股 | AAPL、MSFT、NVDA、AMZN、GOOGL、META、TSLA | 7 |
| L4 扩展池 | 事前登记的持仓或其他研究对象 | 动态 |

11 个板块 ETF 已与 State Street 官方产品分类核对。<Cite ref="turn542775search3"/>

SPY、QQQ 可以作为额外的因子代理或基线资产，但不能与 SPX、NDX 的实际收益标签混用。

### 推荐：市场因子—板块因子—个股残差

<box border radius="lg" padding={3}>
  <svg viewBox="0 0 340 222" width="100%">
    <rect x="102" y="8" width="136" height="36" rx="6" fill="#64748b" fillOpacity=".13" stroke="#64748b"/>
    <text x="170" y="30" textAnchor="middle" fontSize="12" fontWeight="600" fill="currentColor">共同市场因子</text>
    <path d="M170 44 V59 M53 59 H287 M53 59 V76 M170 59 V76 M287 59 V76" fill="none" stroke="currentColor" opacity=".4"/>
    {#each [{x:7,n:"科技 XLK"},{x:124,n:"可选消费 XLY"},{x:241,n:"通信 XLC"}] as s}
      <rect x={s.x} y="76" width="92" height="38" rx="5" fill="#2563eb" fillOpacity=".08" stroke="#64748b"/>
      <text x={s.x+46} y="99" textAnchor="middle" fontSize="11" fill="currentColor">{s.n}</text>
      <line x1={s.x+46} x2={s.x+46} y1="114" y2="136" stroke="currentColor" opacity=".4"/>
    {/each}
    {#each [{x:7,n:"MSFT · NVDA",m:"AAPL"},{x:124,n:"AMZN",m:"TSLA"},{x:241,n:"GOOGL",m:"META"}] as s}
      <rect x={s.x} y="136" width="92" height="48" rx="5" fill="#64748b" fillOpacity=".08" stroke="#64748b"/>
      <text x={s.x+46} y="155" textAnchor="middle" fontSize="10" fill="currentColor">{s.n}</text>
      <text x={s.x+46} y="170" textAnchor="middle" fontSize="10" fill="currentColor">{s.m}</text>
    {/each}
    <text x="170" y="208" textAnchor="middle" fill="currentColor" fontSize="11">个股预测 = 共同因子贡献 + 特异性贡献</text>
  </svg>
  <caption>选取三个板块示意，完整系统覆盖11个板块；这是因子依赖结构，不是严格的指数成分加总树。</caption>
</box>

对于板块：

\[
r_{s,t}=\alpha_s+\beta_s r_{m,t}+u_{s,t}
\]

对于个股：

\[
r_{i,t}=\alpha_i+\beta_{i,m}r_{m,t}
+\beta_{i,s}u_{s,t}+\epsilon_{i,t}
\]

其中 \(u_s\) 是剔除市场共同因子后的板块收益。

【工程】初始参数建议：

| 参数 | V0.1 推荐值 |
|---|---:|
| Beta 估计窗口 | 252 个历史交易日 |
| 最低有效观测 | 126 |
| 短窗口敏感性诊断 | 63 个交易日 |
| Beta 更新频率 | 每周，按冻结规则执行 |
| 估计方法 | OLS 基线，Ridge 候选 |
| 协方差处理 | 收缩估计 |
| 预测分布 | Student-t 或历史残差联合抽样 |
| 独立个股新闻修正 | 初期仅作为候选模型 |

必须联合生成市场、板块和个股情景，不能把各层概率独立相乘。

MinT 的确适用于有数学聚合约束的层级预测，但 SPX、NDX、11 个 ETF 与 MAG7 存在重叠、跟踪误差、权重变化和非完整覆盖等问题，不能直接强制加总。<Cite refs={["turn532152search4","turn532152search8"]}/>

---

## A7. 现有历史冲击引擎如何进入预测体系

建议完整保留现有的四种可比性状态。

| 历史证据状态 | 新预测引擎的处理 |
|---|---|
| `CLEAN` | 允许生成历史事件特征 |
| `WEAKER_MIXED` | 作为单独候选特征，默认不影响主模型 |
| `NOT_COMPARABLE` | 禁止作为同类历史证据使用 |
| `REQUIRED_VERIFICATION_NOT_RUN` | Fail-closed，禁止进入预测特征 |

但历史引擎的最小样本门槛，**不能直接成为预测引擎的最小样本门槛**。

例如，历史事件只有三次，其中三次上涨，不能直接输出 100% 上涨概率。即使采用均匀先验的 Beta-Binomial 简单估计：

\[
p\mid data\sim Beta(1+3,1+0)
\]

后验均值也只是 80%，95% 可信区间约为 40%—99%。

这仍然依赖事件可交换性及先验假设，并没有证明当前事件的真实预测概率。

### 建议建立四个竞争模型

| 模型 | 输入 | 用途 |
|---|---|---|
| M0 | 历史上涨频率、零收益等简单基线 | 最低能力门槛 |
| M1 | 行情、波动率、市场因子 | 传统量化模型 |
| M2 | M1 + 宏观事件特征 | 检验宏观增值 |
| M3 | M2 + 历史 Episode + 新闻结构化特征 | 检验现有知识引擎的增值 |

研究重点不应该只是 M3 的准确率，而是：

\[
\Delta L=L(M2)-L(M3)
\]

如果 M3 长期不能超越 M2，说明历史事件知识引擎虽然可能具有解释和检索价值，但暂未证明其预测增值。

这一结论对于整个项目非常重要：**知识价值与预测价值必须独立评价。**

---

# B. 知识图谱与事件存储 Schema

## B1. 架构选择

【工程】建议初期采用：

| 技术 | 职责 |
|---|---|
| SQLite | 权威预测账本、状态、实体和边关系 |
| Parquet | 行情、特征矩阵、历史收益与批量评分 |
| 内容寻址文件存储 | 原始新闻证据、数据快照、模型文件 |
| MLflow | 实验追踪、模型版本与候选模型注册 |
| NetworkX / RDF 导出 | 知识图谱查询和交换 |
| Neo4j | 后续图谱规模与查询需求增加后再评估 |

第一阶段不必引入复杂图数据库。知识图谱是语义关系层，预测账本才是事实权威层。

推荐参照 [W3C PROV-O](https://www.w3.org/TR/prov-o/) 的 Entity、Activity、Agent 以及派生关系设计证据追溯。<Cite ref="turn759361search4"/>

## B2. 核心实体

| Entity | 关键字段 |
|---|---|
| `event` | `event_id`, `event_type`, `entity_id`, `event_time`, `published_at`, `first_seen_at`, `source_ref`, `surprise_value`, `surprise_unit`, `event_version` |
| `episode` | `episode_id`, `anchor_event_id`, `horizon_id`, `cohort_hash`, `comparability_status`, `regime_id`, `sample_n`, `q25`, `q50`, `q75` |
| `asset` | `asset_id`, `symbol`, `issuer_id`, `asset_type`, `exchange`, `currency`, `listing_valid_from`, `listing_valid_to` |
| `sector` | `sector_id`, `classification_system`, `classification_version`, `sector_code`, `proxy_asset_id` |
| `prediction` | `prediction_id`, `asset_id`, `target_id`, `origin_at`, `p_up`, `expected_return`, `distribution_ref`, `model_version`, `protocol_hash`, `input_hash` |
| `outcome` | `outcome_id`, `asset_id`, `target_id`, `horizon_end_at`, `open_price`, `close_price`, `actual_return`, `price_basis`, `source_hash`, `revision_id` |
| `attribution` | `attribution_id`, `prediction_id`, `outcome_id`, `reason_code`, `evidence_ref`, `counterfactual_delta_loss`, `status`, `reviewer_id` |
| `regime` | `regime_id`, `regime_definition_version`, `as_of_at`, `state_probabilities`, `feature_hash`, `classification_status` |

另外八个基础实体也建议纳入：

| Entity | 职责 |
|---|---|
| `source_artifact` | 原始证据快照 |
| `feature_snapshot` | 预测时点冻结特征 |
| `universe_snapshot` | 预测资产池及纳入规则 |
| `forecast_slot` | 应当产生预测的任务清单 |
| `protocol` | 预注册研究合同 |
| `model_version` | 模型、训练数据和代码版本 |
| `score` | 预测与实际结果的可复算评价 |
| `hypothesis` | 从归因产生的待验证经验 |

## B3. 知识关系链

<box border radius="lg" padding={3}>
  <svg viewBox="0 0 340 332" width="100%">
    {#each [{x:8,y:8,w:100,n:"Event"},{x:120,y:8,w:100,n:"Episode"},{x:232,y:8,w:100,n:"Regime"},{x:100,y:70,w:140,n:"FeatureSnapshot"},{x:100,y:129,w:140,n:"Prediction"},{x:8,y:129,w:76,n:"Asset"},{x:256,y:129,w:76,n:"Outcome"},{x:100,y:188,w:140,n:"Attribution"},{x:100,y:247,w:140,n:"Hypothesis"},{x:100,y:300,w:140,n:"ValidatedRule"}] as a}
      <rect x={a.x} y={a.y} width={a.w} height="30" rx="5" fill={["Prediction","ValidatedRule"].includes(a.n)?"#2563eb":"#64748b"} fillOpacity=".10" stroke="#64748b"/>
      <text x={a.x+a.w/2} y={a.y+19} fontSize="11" fontWeight="500" textAnchor="middle" fill="currentColor">{a.n}</text>
    {/each}
    <g stroke="currentColor" strokeWidth="1.1" opacity=".45" fill="none">
      <path d="M58 38 V53 H170 V70 M170 38 V70 M282 38 V53 H170"/>
      <path d="M170 100 V129 M84 144 H100 M240 144 H256 M170 159 V188 M294 159 V203 H240 M170 218 V247 M170 277 V300"/>
      <path d="M166 123 L170 129 L174 123 M166 182 L170 188 L174 182 M166 241 L170 247 L174 241 M166 294 L170 300 L174 294"/>
    </g>
    <g fill="currentColor" fontSize="9">
      <text x="178" y="116">used</text>
      <text x="178" y="175">evaluated_by</text>
      <text x="178" y="235">suggests</text>
      <text x="178" y="291">confirmed_by</text>
    </g>
  </svg>
  <caption>只有通过独立样本验证的假设才能成为正式可复用规则。归因不能直接生成已确认知识。</caption>
</box>

例如，知识图谱可以回答：

> 哪些 FOMC 类事件在高波动状态下出现过错误预测？错误究竟源于市场因子预测、新闻输入还是事件可比性？修正后是否在未来样本中确实改善了成绩？

但不能因为图谱中某个新闻事件连接到了某次价格下跌，就把边的语义标记为 `CAUSES`。

建议使用 `ASSOCIATED_WITH`、`USED_AS_EVIDENCE`、`DIAGNOSTIC_SUPPORT` 等弱语义关系。

## B4. 双时间与不可变追加

必须区分：

| 时间轴 | 作用 |
|---|---|
| Valid Time | 该事实所描述的现实有效时间 |
| Transaction Time | 系统知道并记录该事实的时间 |

每个可修订事实至少记录：

```text
valid_from
valid_to
recorded_at
supersedes_id
source_version
payload_hash
```

例如，某次宏观数据对应 11 月经济活动，但 12 月发布，次年又发生修订。

历史重放时，必须返回当时所知版本，而不是今天看到的最终值。

ALFRED 可以帮助恢复宏观数据的历史版本，不过其日期级 vintage 本身未必足够证明某个值在当日 07:30 已可取得，还需要配合正式发布时间和数据可用性记录。<Cite ref="turn153252search1"/>

## B5. 预注册与预测账本哈希

建议至少冻结五种哈希：

| Hash | 对应对象 |
|---|---|
| `protocol_hash` | 研究合同、指标、门槛、假设 |
| `input_hash` | 预测使用的数据和证据 |
| `model_hash` | 模型参数、代码、提示词、配置 |
| `universe_hash` | 当日完整研究资产池 |
| `prediction_hash` | 实际提交的预测字节 |

每日账本继续构造链式哈希：

\[
H_t=SHA256(H_{t-1}\Vert payload_t)
\]

序列化使用固定规范，例如 [RFC 8785 JSON Canonicalization Scheme](https://www.rfc-editor.org/rfc/rfc8785)。

但必须明确：**本地哈希只能验证内容一致性，不能单独证明预测确实在收盘前存在。**

需要同时使用独立时间戳、远程追加记录或具备保留策略的存储服务。只保存本地 SQLite 和 Git 提交日期仍然存在事后重建账本的可能。

---

# C. 收盘验证与误差归因

## C1. 预测任务与实现结果的状态机

最重要的设计之一，是在生成预测前先生成应预测清单 `forecast_slot`。

否则系统可能在某天判断困难时不输出预测，最终只统计容易预测的日期。

| 状态 | 含义 |
|---|---|
| `EXPECTED` | 当日应预测对象 |
| `COMMITTED` | 预测及时写入冻结账本 |
| `LATE` | 超过预测截止时间 |
| `MISSING` | 预测缺失 |
| `ABSTAIN` | 明确拒绝给出模型预测 |
| `HORIZON_PENDING` | 收益窗口未结束 |
| `AWAITING_DATA` | 窗口已结束，但行情未取得 |
| `OUTCOME_VERIFIED` | 实际结果通过校验 |
| `SCORED` | 评价完成 |
| `OUTCOME_REVISED` | 行情发生后续修订 |

研究预测不需要交易意义上的订单成交 `fill`。建议拆分为 `forecast_filled`、`outcome_available` 和 `outcome_verified`。

核心运营指标：

\[
ForecastCoverage=\frac{N_{committed}}{N_{expected}}
\]

\[
OutcomeCoverage=\frac{N_{verified}}{N_{matured}}
\]

两周工程验收可以采用以下阈值，但它们不属于统计能力门槛。

| 指标 | 建议门槛 |
|---|---:|
| 预测迟到或回填为正常预测 | 0 |
| 预测覆盖率 | ≥98% |
| 成熟结果验证覆盖率 | ≥99% |
| 原始预测修改次数 | 0 |
| 时间泄漏违规次数 | 0 |
| 同一输入重复运行的评分差异 | 0 |
| 每个异常是否有明确记录 | 100% |

拒绝预测也需要单独报告，防止覆盖率被选择性改善。

建议同时建立两套评价结果：模型在实际发出预测的子集表现，以及完整资产池上采用事前冻结基线兜底后的系统表现。

---

## C2. 何时算实际结果已经实现？

\[
Matured=\mathbf1(now\ge horizon\_end)
\]

但 `Matured` 不代表 `Verified`。

正常交易日 16:00 后，可以进入结果采集阶段；如果行情源还未完成数据更新，状态仍然是 `AWAITING_DATA`。

需要校验：

| 检查项 | 判定 |
|---|---|
| 交易日期 | 与目标交易日一致 |
| 实际收盘时间 | 与交易所日历一致 |
| 行情完整性 | 所需 Open/Close 均存在 |
| 价格口径 | 与预测目标预注册口径一致 |
| 公司行为 | 拆股、分红等已按规则处理 |
| 异常值 | 超出阈值时进入复核而非自动删除 |
| 数据版本 | 保存初始及后续修订记录 |

不允许将未完成 horizon 当作预测失败。

也不允许使用今天下载的复权历史序列去覆盖此前保存的 point-in-time 行情快照。

---

## C3. 误差归因分类树

这里需要对你最初提出的“模型错 / 输入错 / 事件不可比 / 纯噪声”做一个关键修正：

**单次预测误差不能完整识别其真实原因。纯噪声通常不是可以通过一天数据证明的类别。**

建议建立如下诊断树。

<box border radius="lg" padding={3} gap={2}>
  <row justify="center">
    <box border radius="md" padding={2} width="82%" align="center">
      **预测误差或异常评分**
    </box>
  </row>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  {#each [{q:"实际收益及数据口径正确？",a:"OUTCOME_ERROR",detail:"结果标签或行情错误"},{q:"盘前输入是否正确、完整且可用？",a:"INPUT_ERROR",detail:"输入值、时间或版本错误"},{q:"新闻及事件身份正确？",a:"EVENT_IDENTITY_ERROR",detail:"主体、方向、单位或事件识别错误"},{q:"历史可比性门执行正确？",a:"COMPARABILITY_ERROR",detail:"匹配或门禁实现缺陷"},{q:"是否存在截点后的新增信息？",a:"POST_CUTOFF_SHOCK",detail:"记录信息创新，不自动豁免模型"},{q:"能否复现模型结构或实现缺陷？",a:"MODEL_DEFECT",detail:"代码错误或可复现的模型问题"}] as n}
    <row align="center" gap={1}>
      <box flex={5} border radius="md" padding={2}>
        <text weight="medium" size="sm">{n.q}</text>
      </box>
      <col flex={1} align="center" gap={0}>
        <caption>{n.a==="POST_CUTOFF_SHOCK"||n.a==="MODEL_DEFECT"?"是":"否"}</caption>
        <icon name="arrow-right" color="secondary" size="sm"/>
      </col>
      <box flex={5} background="surface-secondary" radius="md" padding={2} gap={1}>
        <text size="xs" weight="medium">{n.a}</text>
        <caption>{n.detail}</caption>
      </box>
    </row>
    <row gap={1}>
      <box flex={5} align="center" gap={0}>
        <caption>{n.a==="POST_CUTOFF_SHOCK"||n.a==="MODEL_DEFECT"?"否":"是"}</caption>
        <icon name="arrow-down" color="secondary" size="sm"/>
      </box>
      <box flex={6}/>
    </row>
  {/each}
  <row>
    <box flex={5} border radius="md" padding={2} gap={1}>
      **UNEXPLAINED**

      <caption>保留未解释残差，等待跨样本检验。</caption>
    </box>
    <box flex={6}/>
  </row>
  <caption>这是诊断顺序，不是互斥的因果证明。一个预测允许附加多个诊断标签。</caption>
</box>

### 归因裁决规则

| 归因 | 最低证据要求 | 是否可立即修复 |
|---|---|---|
| `OUTCOME_ERROR` | 行情、日期或收益公式存在可复现错误 | 是 |
| `INPUT_ERROR` | 截止前已可用数据与实际输入不一致 | 是 |
| `EVENT_IDENTITY_ERROR` | 来源证实事件身份、主体或数值识别错误 | 是 |
| `COMPARABILITY_ERROR` | 冻结门禁被错误执行或必要条件缺失 | 是 |
| `POST_CUTOFF_SHOCK` | 证实新信息发生于预测之后 | 否 |
| `MODEL_DEFECT` | 代码错误或可复现的模型违约 | 是 |
| `MODEL_MISSPECIFICATION_CANDIDATE` | 多次出现同类结构性残差 | 需验证 |
| `REGIME_CHANGE_SUSPECTED` | 预注册漂移检测条件触发 | 需验证 |
| `CONSISTENT_WITH_NOISE` | 残差与既定预测分布相容 | 不修复 |
| `UNEXPLAINED` | 暂无充分证据完成归因 | 不修复 |

尤其注意：

一个实际结果落在预测 80% 区间之外，不一定意味着模型错误。一个校准正确的模型也应当有大约 20% 的结果落在区间之外。

新增盘中新闻可以解释当日为什么难以预测，但不能把这一天从模型评分中删除。

## C4. 用反事实重放辅助归因

【工程】当出现输入错误时，可以做冻结模型的反事实重放：

\[
\Delta L_{input}
=L(F(x_{original}),y)
-L(F(x_{corrected}),y)
\]

如果修复输入后误差下降，可以说明该次输入错误与评分变化有关。

但必须区分两种重放：

| Replay | 可用数据 | 证据意义 |
|---|---|---|
| `ASOF_CORRECTED_REPLAY` | 截止前真实可用、但原模型未正确使用的信息 | 工程修复价值 |
| `HINDSIGHT_ORACLE_REPLAY` | 截止后才取得的信息 | 事后诊断，非可实现预测能力 |

两类重放均不得替换原始成绩。

---

## C5. 基线体系

你提出的三项基线全部值得保留，但还需要增加最朴素的基线。

| ID | 基线 | 定义 |
|---|---|---|
| B0 | 零收益 | \(\hat r_t=0\) |
| B1 | 昨日收益延续 | \(\hat r_t=r_{t-1}\) |
| B2 | 均值回复 | \(\hat r_t=\mu-\kappa(r_{t-1}-\mu)\) |
| B3 | 市场 Beta | \(\hat r_{s,t}=\alpha_s+\beta_s\hat r_{SPY,t}\) |
| B4 | 历史均值 | \(\hat r_t=\bar r_{past}\) |
| B5 | 历史上涨频率 | \(\hat p_t=(n_{up}+1)/(n+2)\) |
| B6 | 无信息概率 | \(\hat p_t=0.5\) |

【工程】B5 建议作为主要 Brier Score 基线，采用截至上一交易日的 252 日滚动窗口；B1/B2/B3 的点预测使用历史样本外残差分布转换为概率预测，以便公平比较。

B3 特别容易出现前视：

预测时应使用 SPY 的预测收益，而不是当日 SPY 实际收益。

收盘后可以计算：

\[
u_{s,t}=r_{s,t}-\alpha_s-\beta_s r_{SPY,t}
\]

但它只用于因子诊断。

例如对于某个板块，预测误差可以分解为：

\[
e_s=\beta_s(r_m-\hat r_m)+(u_s-\hat u_s)
\]

从而识别究竟是大盘预测错误向板块传递，还是板块自身的残差预测错误。

这比逐只资产让 LLM 重新解释新闻更具有可复算性。

---

## C6. 评分与升级门禁

建议新增标准化技能分数：

\[
BSS=1-\frac{BS_{model}}{BS_{baseline}}
\]

| Brier Skill Score | 含义 |
|---|---|
| >0 | 优于对应基线 |
| =0 | 与基线一致 |
| 为负 | 不如基线 |

但单纯 BSS 为正，还不能进行版本升级。

建议冻结三条主要研究假设：

| 假设 | 主要检验 |
|---|---|
| H1 | 市场预测模型优于历史上涨频率基线 |
| H2 | 板块因子模型优于简单市场 Beta 基线 |
| H3 | Episode/新闻特征为基础模型提供增量预测能力 |

【工程】初始确认性研究预算设为：

```yaml
family_alpha: 0.05
hypotheses: [H1, H2, H3]
alpha_per_hypothesis: 0.0166666667
alternative: one_sided
power_target: 0.80
primary_metric: brier_loss_difference

minimum_effect:
  relative_brier_skill: 0.02

evaluation:
  unit: trading_session
  method: paired_loss_difference
  sequential_peeking: prohibited
  final_sample_size: power_analysis_required
```

2% Brier Skill 是建议的最低实际效应量，不是文献公认门槛，需要在确认性验证开始前正式签署。

对于每日配对损失差：

\[
d_t=L_{baseline,t}-L_{model,t}
\]

需要检验模型的平均损失改善是否成立。

【文献】可以参考：

- Diebold & Mariano, 1995，[Comparing Predictive Accuracy](https://doi.org/10.1080/07350015.1995.10524599)：比较两个模型的预测损失。
- Giacomini & White, 2006，[Tests of Conditional Predictive Ability](https://doi.org/10.1111/j.1468-0262.2006.00718.x)：考察给定信息条件下的预测能力差异。

这些方法需要根据序列相关性、估计窗口、模型嵌套关系及有效样本量选择适用的推断方案，不能机械套用。<Cite refs={["turn153252search8","turn153252search3"]}/>

对于现阶段，建议交易日级聚合损失、HAC 长期方差估计或经过验证的区块 Bootstrap。

---

# D. 体系迭代与自改进闭环

## D1. 最值得借鉴的七套研究方法

| 方法体系 | 推荐来源 | 对项目的价值 |
|---|---|---|
| M-Competition | [M4 Competition, 2020](https://doi.org/10.1016/j.ijforecast.2019.04.014) | 公共基准、冻结测试集、点预测与区间共同评价 |
| Model Risk Management | [美联储 SR 26-2](https://www.federalreserve.gov/supervisionreg/srletters/SR2602.htm) | 模型治理、验证、使用边界及风险管理 |
| Model Risk Management | [英国 PRA SS1/23](https://www.bankofengland.co.uk/prudential-regulation/publication/2023/may/model-risk-management-principles-for-banks-ss) | 模型登记、独立挑战、持续监督 |
| Probabilistic Forecasting | [Gneiting & Raftery, 2007](https://doi.org/10.1198/016214506000001437) | Brier、Log Loss、CRPS 等适当评分规则 |
| Predictive Ability Testing | [Giacomini & White, 2006](https://doi.org/10.1111/j.1468-0262.2006.00718.x) | 检验真实样本外预测增值 |
| Financial Backtest Overfitting | [Bailey et al., 2017](https://escholarship.org/uc/item/4w1110bb) | 控制候选模型反复试验产生的虚假优势 |
| Sequential Inference | [Howard et al., 2021](https://arxiv.org/abs/1810.08240) | 在相应假设成立时，支持序贯有效的置信区间 |

### 一个重要的监管规范更新

经联网核查，美国美联储、OCC 和 FDIC 已于 **2026 年 4 月 17 日**发布新版模型风险管理指引。

原来的 **SR 11-7 已被 SR 26-2 取代**。英国 SS1/23 也存在 2026 年 4 月更新版本。

因此你的新项目应当引用最新版本，同时保留 SR 11-7 作为历史方法来源。<Cite refs={["turn598180search0","turn542775search1"]}/>

这些是银行监管指引，并不意味着个人量化研究系统直接承担同样的监管义务，但其模型治理原则具有很高借鉴价值。

## D2. 五级知识成熟度

这是我认为你的知识图谱最需要增加的能力之一。

| Level | 状态 | 进入条件 | 是否允许改变正式模型 |
|---|---|---|---|
| K0 | `OBSERVATION` | 观察到一次误差或市场现象 | 否 |
| K1 | `HYPOTHESIS` | 提出可证伪的解释 | 否 |
| K2 | `EXPLORATORY_SUPPORTED` | 探索性样本存在支持 | 否 |
| K3 | `OOS_CONFIRMED` | 独立样本外检验通过 | 可以申请 |
| K4 | `OPERATIONAL_VALIDATED` | 正式运行并通过持续监督 | 是 |

知识图谱中的边也必须携带成熟度。

例如，“高通胀事件中成长股表现与历史模式不同”可以被记录为 K0 或 K1，但未经独立验证不能变成正式预测规则。

这可以防止系统在每天收盘后积累大量貌似合理、实际不可证伪的经验。

## D3. 每日预测到底能积累多少信息？

假设每天预测：

- 2 个指数；
- 11 个板块；
- 7 个个股。

每天产生 20 条预测，一年约产生 5,040 条预测记录。

**但 5,040 条预测记录，不等于 5,040 个独立市场实验。**

<card gap={3}>
  <title>记录规模与有效信息量</title>
  <grid columns={2}>
    <grid-item>
      <caption>一年预测记录</caption>
      <title size="2xl" tabularNums={true}>5,040</title>
    </grid-item>
    <grid-item>
      <caption>一年交易日</caption>
      <title size="2xl" tabularNums={true}>约252</title>
    </grid-item>
  </grid>
  <box gap={1}>
    <caption>原始资产预测记录</caption>
    <box background="#64748b" height={16} width="100%" radius="sm"/>
    <caption>市场共同时间观测</caption>
    <box background="#2563eb" height={16} width="5%" radius="sm"/>
  </box>
  <caption>截面资产可以提供额外信息，但其有效信息量取决于资产相关性和检验目标；独立时间观测不会因资产数量而自动增加。</caption>
</card>

### 截面相关性的影响

【推导】在各资产损失差方差相等、相关性相同的简化假设下，每日有效截面样本量近似为：

\[
N_{eff}=\frac{m}{1+(m-1)\rho}
\]

{@body const [assets,setAssets]=DIL.useState(20)}
{@body const [corr,setCorr]=DIL.useState(0.6)}
{@body const [days,setDays]=DIL.useState(252)}
{@body const neff=assets/(1+(assets-1)*corr)}
<card gap={3}>
  <title>多资产有效样本量估算器</title>
  <row align="center">
    <label>每日预测资产数</label>
    <spacer/>
    **{assets}**
  </row>
  <slider min={1} max={50} step={1} value={assets} onChange={setAssets}/>
  <row align="center">
    <label>资产间平均损失相关性</label>
    <spacer/>
    **{corr.toFixed(2)}**
  </row>
  <slider min={0} max={1} step={0.05} value={corr} onChange={setCorr} marks={[{"value":0,"label":"独立"},{"value":0.5,"label":"中等相关"},{"value":1,"label":"完全相关"}]}/>
  <row align="center">
    <label>交易日数</label>
    <spacer/>
    **{days}**
  </row>
  <slider min={10} max={1000} step={1} value={days} onChange={setDays}/>
  <divider/>
  <grid columns={2}>
    <grid-item>
      <caption>原始预测记录数</caption>
      <title size="xl" tabularNums={true}>{(assets*days).toLocaleString("en-US")}</title>
    </grid-item>
    <grid-item>
      <caption>简化有效样本量</caption>
      <title size="xl" tabularNums={true}>{Math.round(neff*days).toLocaleString("en-US")}</title>
    </grid-item>
    <grid-item>
      <caption>每日有效截面样本</caption>
      <title size="lg" tabularNums={true}>{neff.toFixed(2)}</title>
    </grid-item>
    <grid-item>
      <caption>信息保留比例</caption>
      <title size="lg" tabularNums={true}>{(neff/assets*100).toFixed(1)}%</title>
    </grid-item>
  </grid>
  <box background="surface-tertiary" height={12} radius="full" clip={true}>
    <box background="#64748b" height={12} width={`${neff/assets*100}%`} radius="full"/>
  </box>
  <caption>简化推导，假设交易日之间独立。相关性应当使用实际评分损失差的相关性，而非机械使用股票收益相关性；不能直接用于最终显著性检验。</caption>
</card>

因此，如果主要研究的是宏观冲击对市场预测的增值，统计单位应优先选择交易日或独立事件 episode，而不是资产—交易日记录。

### 单条方向预测的信息量上限

【推导】对于一个二元涨跌结果：

\[
H(Y)\le1\ \text{bit}
\]

一天只有一个市场方向结果，因此至多揭示一个二元结果的信息量。

如果方向对称，预测正确率为 55%，且预测错误具有对称性，则简化二元信道的信息量为：

\[
I=1-H_2(0.55)\approx0.0072\ \text{bit}
\]

| 假设方向准确率 | 每次方向预测的信息量 |
|---:|---:|
| 50% | 0 bit |
| 52% | 0.0012 bit |
| 55% | 0.0072 bit |
| 60% | 0.0290 bit |
| 65% | 0.0659 bit |
| 70% | 0.1187 bit |

这是简化对称二元模型的理论结果，不是金融市场实测信息量，也不适用于完整连续收益预测。

其研究意义在于：每天只记录一句涨跌判断，会丢掉大量关于置信度、幅度、尾部风险及共同因子的信息。

所以我不建议系统只学习“今天判断正确还是错误”。

---

## D4. 需要多少天才能检验一个假设？

下面提供一个方向预测的示例功效分析。

假设：

- 零假设准确率为 50%；
- 单侧检验；
- \(\alpha=0.05/3\)；
- 统计功效 80%；
- 每日预测相互独立；
- 不进行重复窥视。

采用正态近似：

\[
n\approx
\frac{
\left[z_{1-\alpha}\sqrt{p_0(1-p_0)}
+z_{0.8}\sqrt{p_1(1-p_1)}\right]^2
}{(p_1-p_0)^2}
\]

<card gap={3}>
  <title>不同预测能力所需独立交易日</title>
  {#each [{p:"52%",n:5510},{p:"55%",n:880},{p:"60%",n:217},{p:"65%",n:94},{p:"70%",n:52}] as a}
    <box gap={1}>
      <row>
        <text weight="medium">{a.p} 方向准确率</text>
        <spacer/>
        <text tabularNums={true}>{a.n.toLocaleString("en-US")} 日</text>
      </row>
      <box height={13} background="surface-tertiary" radius="sm" clip={true}>
        <box background="#64748b" width={`${a.n/5510*100}%`} height={13} radius="sm"/>
      </box>
      <caption>约 {(a.n/252).toFixed(2)} 个交易年</caption>
    </box>
  {/each}
  <caption>理论规划值，非精确二项检验结果；真实金融市场存在方向基准不对称、时间相关和选择偏差，实际要求可能更高。</caption>
</card>

如果市场历史上涨频率本身为 54%，那么 55% 的方向准确率并没有体现出相对市场基础概率的明显优势。

因此真正的确认性研究，应针对模型与基线的配对损失改善进行样本量规划。

令标准化效应量为：

\[
d=\frac{E[d_t]}{\sigma_{d_t}}
\]

在独立观测、相同单侧 α 和功效假设下：

\[
n\approx\frac{(2.128+0.842)^2}{d^2}
\]

| 标准化改善效应 | 近似所需有效交易日 | 时间 |
|---:|---:|---:|
| 0.10 | 882 | 3.5 年 |
| 0.15 | 392 | 1.6 年 |
| 0.20 | 221 | 10.5 个月 |
| 0.30 | 98 | 4.7 个月 |
| 0.50 | 36 | 1.7 个月 |

如果主要检验的是实际 Brier 损失改善，应该使用配对损失差的方差及长期方差来计算，而不是直接使用上表作为冻结样本量。

**两周可以证明系统能够运行，不能证明系统能够预测美股。**

对于低频宏观事件，确认机制的周期可能更长。即使拥有数千条板块与个股预测，独立 FOMC、CPI 或 EIA 事件次数仍然有限。

## D5. 每日学习与模型升级必须解耦

| 周期 | 允许执行 | 禁止执行 |
|---|---|---|
| 每日 | 评分、归因、发现缺陷、追加假设 | 因单日表现调整模型 |
| 每周 | 数据质量审计、归因汇总、按预定规则更新参数 | 挑选最近表现最好的模型直接替换 |
| 每月 | 候选模型开发、滚动探索性实验 | 使用已反复观察的样本冒充独立测试集 |
| 达到冻结样本量 | 确认性检验、版本升级审查 | 事后调整假设或主要指标 |
| 模型失效时 | 暂停、回滚、降级至基线 | 删除失败预测 |

这里需要区分两类模型变化：

1. **预注册算法的正常更新**，例如每周使用固定 252 日窗口重新估计 Beta。
2. **研究者修改算法**，例如增加新特征、改变概率校准方式、调整历史事件匹配门槛。

前者是既定模型流程的一部分，后者属于新模型版本，需要重新验证。

## D6. Champion–Challenger 模型

<box border radius="lg" padding={3} gap={2}>
  <grid columns={2}>
    <grid-item>
      <box border radius="md" padding={2} gap={1}>
        <caption>正式模型</caption>
        **Champion V1**
        <text size="sm">保持冻结，持续累计正式成绩。</text>
      </box>
    </grid-item>
    <grid-item>
      <box border radius="md" padding={2} gap={1}>
        <caption>影子运行</caption>
        **Challenger V2**
        <text size="sm">同时间、同资产、同目标生成预测。</text>
      </box>
    </grid-item>
  </grid>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  <box border radius="md" padding={2} align="center">
    **Paired Out-of-Sample Evaluation**

    <caption>每日配对损失差 · 冻结样本量 · α预算</caption>
  </box>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  <grid columns={2}>
    <grid-item>
      <box background="surface" border radius="md" padding={2}>
        <text color="success" weight="medium">通过升级门</text>
        <caption>生成新正式版本，保留全部旧成绩。</caption>
      </box>
    </grid-item>
    <grid-item>
      <box background="surface" border radius="md" padding={2}>
        <text color="secondary" weight="medium">未通过</text>
        <caption>保持影子运行、停止或记录证据不足。</caption>
      </box>
    </grid-item>
  </grid>
</box>

建议版本升级门：

| Gate | 条件 |
|---|---|
| G0 | 时间边界及数据质量通过 |
| G1 | 训练和预测结果可复算 |
| G2 | 完整保留失败与缺失记录 |
| G3 | 达到冻结有效样本量 |
| G4 | 相对主要基线改善达到实际效应门槛 |
| G5 | 预注册确认性检验通过 |
| G6 | 关键板块、时期和风险状态无未经解释的重大退化 |
| G7 | 独立评审通过、回滚方案可用 |

G6 的退化定义和容忍范围也需要预注册，避免看到结果之后任意否决或放行。

如果你坚持每天检查是否达到显著性，可以研究置信序列或正式的序贯检验方法；但普通固定样本 p 值不能在每天重复查看后仍按原 α 解释。

---

## D7. 金融预测中的八种典型失败模式

| 失败模式 | 表现 | 对策 |
|---|---|---|
| Regime Confusion | 把不同货币政策与波动环境下的事件视为同类 | 事前可计算的 regime 门 |
| Look-ahead Bias | 使用08:30数据生成07:30预测 | Point-in-time 快照 |
| Survivorship Bias | 用今天的MAG7、指数成分回看历史 | 动态历史资产池 |
| Selection Bias | 只统计成功匹配或成功预测的样本 | 完整 forecast slot |
| Narrative Overfitting | 每次涨跌都有事后合理解释 | 事前机制声明与未来验证 |
| Cross-sectional Pseudoreplication | 把20个相关资产当20个独立实验 | 交易日级统计、联合依赖建模 |
| Confidence Inflation | 小样本历史事件被转换为高置信概率 | 收缩估计、概率校准 |
| Adaptive Overfitting | 根据连续几天结果不断改模型 | Champion–Challenger、冻结测试 |

对于 regime 模块，V0.1 不需要立即上复杂的 HMM。

建议先用滞后波动率、趋势、利率变化和已知宏观日程定义少量可观测状态；如采用隐状态模型，必须使用预测时点的 filtered probability，而不是使用未来观测得到的 smoothed probability。

---

# E. 风险与合规

## E1. 研究记录与投资建议的边界

SEC 对投资顾问的定义不仅包括明确的证券买卖建议，也可能包括以获得报酬为目的、经常向他人提供证券分析或报告的业务。

因此，不是只要避免“买入”两个字，或者添加免责声明，就一定不属于受监管活动。<Cite refs={["turn542775search0","turn542775search4"]}/>

| 表述 | 建议 |
|---|---|
| 模型预测上涨概率为58%，尚未完成样本外验证 | 适合研究记录 |
| 预测与历史基线相比未证明存在增值 | 适合研究记录 |
| 历史事件样本仅有3次，无法支持稳定预测关系 | 适合研究记录 |
| 今日应该增持某股票 | 涉及投资建议 |
| 针对你的资产情况，应降低某板块仓位 | 涉及个性化投资建议 |
| 模型已经保证获利或具备稳定超额收益 | 不应使用未经充分验证的保证性表述 |

私人研究、自用工具、公开媒体分析、收费研究服务和个性化投资咨询的监管边界并不相同。未来如果商业化，应由熟悉实际业务所在地法律的合规人员审查。

建议统一研究记录声明：

> 本系统用于金融预测方法、历史数据及模型性能的研究。所有预测均为具有不确定性的统计估计，不构成证券买卖建议、个性化投资推荐或收益保证。历史表现不代表未来结果。

## E2. 数据授权

| 来源 | 核心风险 | 建议 |
|---|---|---|
| Yahoo Finance | 自动访问、持久存储、第三方行情版权和再分发限制 | 核查授权，不能默认可大规模采集或公开分发 |
| EIA | 大部分政府资料可复用，但存在第三方受保护内容与 API 条款 | 保存来源、遵守调用和复用政策 |
| Fed / FRED / ALFRED | 部分系列来自第三方，授权及发布时间需分别核实 | 按数据系列维护权利信息 |
| BLS | 数据发布时间、修订记录及来源规范 | 保存初始公布版本 |
| GICS / 指数成分 | 分类体系、指数数据与成分权重可能有授权要求 | 不默认允许公开再分发 |

Yahoo 官方服务条款对自动化访问和构建某些聚合数据服务有限制，其 API 条款也包含数据使用方面的要求。EIA 官方政策则明确允许广泛使用和分发其资料，但第三方受保护内容仍有例外。<Cite refs={["turn598180search11","turn598180search15","turn542775search13","turn542775search21"]}/>

官方条款：

[Yahoo Terms of Service](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html) · [EIA API Terms](https://www.eia.gov/opendata/terms-of-service.php) · [EIA Copyright and Reuse](https://www.eia.gov/about/copyrights_reuse.php)

建议每个数据源增加：

```text
license_id
terms_url
terms_checked_at
automated_access_allowed
retention_allowed
redistribution_allowed
commercial_use_allowed
rights_review_status
```

如果授权尚未确定，设置 `rights_review_status=UNVERIFIED`，禁止将原始数据或受限制的派生数据公开打包。

---

# F. 最小可执行的两周落地计划

## F1. 推荐独立 GitHub 项目

项目名建议：

**`daily-market-forecast-lab`**

将原有历史冲击引擎作为只读证据提供模块接入，不修改其历史判词及冻结协议。

```text
daily-market-forecast-lab/
├── README.md
├── pyproject.toml
├── configs/
│   ├── universe.yaml
│   ├── sources.yaml
│   ├── targets.yaml
│   └── schedule.yaml
├── protocols/
│   ├── preregistration.yaml
│   ├── evaluation.yaml
│   ├── attribution.yaml
│   └── promotion_gate.yaml
├── src/
│   ├── market_calendar.py
│   ├── pit_snapshot.py
│   ├── source_registry.py
│   ├── episode_adapter.py
│   ├── event_resolver.py
│   ├── regime_engine.py
│   ├── feature_builder.py
│   ├── baseline_engine.py
│   ├── factor_model.py
│   ├── forecast_engine.py
│   ├── prediction_ledger.py
│   ├── outcome_resolver.py
│   ├── scoring_engine.py
│   ├── attribution_engine.py
│   ├── counterfactual_replay.py
│   ├── hypothesis_registry.py
│   ├── experiment_tracker.py
│   ├── promotion_gate.py
│   └── graph_export.py
├── schemas/
│   ├── ledger.sql
│   ├── prediction.schema.json
│   ├── outcome.schema.json
│   └── attribution.schema.json
├── tests/
│   ├── test_asof_boundary.py
│   ├── test_calendar.py
│   ├── test_immutable_ledger.py
│   ├── test_missing_prediction.py
│   ├── test_horizon_elapsed.py
│   ├── test_scoring.py
│   ├── test_factor_attribution.py
│   ├── test_no_hindsight_replay.py
│   └── test_promotion_gate.py
├── data/                  # 不提交受限制数据
├── artifacts/
├── reports/
└── scripts/
    ├── run_premarket.py
    ├── run_postmarket.py
    ├── run_reconciliation.py
    └── run_weekly_review.py
```

## F2. 两周实施顺序

<box border radius="lg" padding={3} gap={3}>
  <title>10 个工作日工程路线</title>
  <svg viewBox="0 0 350 246" width="100%">
    {#each Array.from({length:10},(_,i)=>i+1) as d}
      <text x={143+(d-1)*20} y="15" fontSize="10" fill="currentColor" textAnchor="middle">{d}</text>
      <line x1={133+(d-1)*20} x2={133+(d-1)*20} y1="22" y2="229" stroke="currentColor" opacity=".07"/>
    {/each}
    {#each [{n:"合同与Schema",s:1,e:2},{n:"PIT与交易日历",s:2,e:3},{n:"基线及因子模型",s:3,e:4},{n:"冻结预测账本",s:4,e:5},{n:"评分及归因",s:5,e:7},{n:"知识图谱与假设库",s:6,e:8},{n:"对抗测试与复算",s:7,e:9},{n:"运行验收",s:9,e:10}] as a,i}
      <text x="4" y={37+i*26} fontSize="10.5" fill="currentColor">{a.n}</text>
      <rect x={133+(a.s-1)*20+1} y={25+i*26} width={(a.e-a.s+1)*20-3} height="16" rx="3" fill={i===7?"#16a34a":i===6?"#d97706":"#64748b"} opacity=".8"/>
    {/each}
    <line x1="233" y1="20" x2="233" y2="231" stroke="currentColor" strokeDasharray="3 3" opacity=".35"/>
    <text x="183" y="242" fontSize="10" fill="currentColor" textAnchor="middle">第一周</text>
    <text x="283" y="242" fontSize="10" fill="currentColor" textAnchor="middle">第二周</text>
  </svg>
</box>

| Day | 实施重点 | 当日验收 |
|---|---|---|
| 1 | 冻结预测目标、资产池、研究合同 | 合同可哈希 |
| 2 | SQLite Schema、事件接口 | 关键实体及版本关系成立 |
| 3 | PIT 数据快照、交易日历 | 未来数据注入测试失败关闭 |
| 4 | B0–B6 基线与因子模型 | 同输入可复算 |
| 5 | 预测账本、盘前任务 | 迟到预测无法伪装成正常记录 |
| 6 | 收盘数据验证、评分引擎 | Brier/Log Loss 等黄金样例通过 |
| 7 | 误差归因与反事实重放 | 原始预测不可覆盖 |
| 8 | 知识图谱及假设登记 | 观察不能直接升级为规则 |
| 9 | 对抗测试、故障注入 | 门禁实际拦截违规输入 |
| 10 | 冻结 V0.1 工程版本 | 完整运行链可审计 |

从第一天就可以开始记录合法数据快照和最简单的基线预测，不必等所有模块完工。

但第一天到第十天如果发生协议、模型或评价口径变化，这些数据必须归入各自版本，不能事后冒充一个统一的冻结确认性样本。

## F3. 每日调度

| 美东时间 | Job | 动作 |
|---|---|---|
| 06:45 | `calendar_check` | 检查是否交易日及实际收盘时间 |
| 07:00 | `create_forecast_slots` | 冻结应预测资产池 |
| 07:05 | `collect_inputs` | 收集授权行情、新闻与官方数据 |
| 07:25 | `seal_input_snapshot` | 冻结输入信息集 |
| 07:25–07:29 | `run_forecast_models` | 正式模型、基线、影子模型预测 |
| 07:30 | `seal_prediction_batch` | 冻结预测账本并提交时间戳 |
| 收盘+15分钟 | `resolve_outcomes` | 取得实际行情 |
| 收盘+30分钟 | `verify_and_score` | 数据校验及评分 |
| 收盘+45分钟 | `run_attribution` | 误差分类及因子分解 |
| 收盘+60分钟 | `register_hypotheses` | 追加候选经验 |
| 下一交易日前 | `reconcile_revisions` | 检查行情修订 |
| 每周 | `weekly_review` | 汇总诊断，不自动升级模型 |

使用支持时区的调度器，或每五分钟启动一次轻量任务调度入口，由程序结合交易日历计算应执行的 job。

对于提前收盘、节假日、任务重试和进程故障，不能只依赖普通固定时间 cron。

## F4. 推荐开源项目

| 项目 | 链接 | 适用组件 |
|---|---|---|
| exchange_calendars | [gerrymanoim/exchange_calendars](https://github.com/gerrymanoim/exchange_calendars) | 交易日历及交易时间 |
| MLflow | [mlflow/mlflow](https://github.com/mlflow/mlflow) | 实验及模型追踪 |
| StatsForecast | [Nixtla/statsforecast](https://github.com/Nixtla/statsforecast) | 统计预测基线与滚动评估 |
| HierarchicalForecast | [Nixtla/hierarchicalforecast](https://github.com/Nixtla/hierarchicalforecast) | 层级预测协调 |
| scikit-learn | [scikit-learn/scikit-learn](https://github.com/scikit-learn/scikit-learn) | Logistic Regression、概率评分与校准 |
| statsmodels | [statsmodels/statsmodels](https://github.com/statsmodels/statsmodels) | 回归、因子模型及统计诊断 |
| NetworkX | [networkx/networkx](https://github.com/networkx/networkx) | 轻量知识图谱 |
| ALFRED | [官方 API 文档](https://fred.stlouisfed.org/docs/api/fred/alfred.html) | 宏观历史版本查询 |
| M4 Benchmark | [M4 Competition](https://github.com/Mcompetitions/M4-methods) | Benchmark 组织方式参考 |

其中交易日历、MLflow 和 ALFRED 的相关功能已通过官方文档核查。MLflow 适合保存运行参数、指标、模型与实验记录，但不能替代独立、不可变的预测账本。<Cite refs={["turn759361search5","turn759361search2","turn153252search9"]}/>

其他项目是建议纳入技术选型的开源组件，本次未逐个安装运行或验证具体版本兼容性。

---

## F5. 最容易自欺的三个点

<box gap={3}>
  <row align="start">
    <box background="surface-secondary" radius="lg" size="40px" align="center" justify="center">
      <icon name="clock-alert" size="xl"/>
    </box>
    <box flex={1} gap={1}>
      **第一：将事后信息伪装成盘前知识。**

      最大风险不是程序把未来日期的数据读进来，而是同一天的08:30宏观数据、新闻修订、共识变化被悄悄纳入07:30预测。

      <text weight="medium" color="secondary" size="sm">防线：逐版本数据可用时间 + 不可变预测账本 + 独立时间证明。</text>
    </box>
  </row>
  <divider/>
  <row align="start">
    <box background="surface-secondary" radius="lg" size="40px" align="center" justify="center">
      <icon name="chart-no-axes-combined" size="xl"/>
    </box>
    <box flex={1} gap={1}>
      **第二：将大量资产记录伪装成大量独立证据。**

      一次市场共同冲击可能导致SPX、NDX、11个板块和MAG7同时预测正确。不能据此宣称获得了20次独立验证。

      <text weight="medium" color="secondary" size="sm">防线：按交易日和事件聚合、配对损失、因子残差、依赖性修正。</text>
    </box>
  </row>
  <divider/>
  <row align="start">
    <box background="surface-secondary" radius="lg" size="40px" align="center" justify="center">
      <icon name="brain" size="xl"/>
    </box>
    <box flex={1} gap={1}>
      **第三：将事后解释能力伪装成学习能力。**

      LLM 每天都能找出一个看似合理的市场解释。解释越来越丰富，并不意味着未来预测越来越准确。

      <text weight="medium" color="secondary" size="sm">防线：假设成熟度管理 + 冻结独立测试 + Champion–Challenger 升级门。</text>
    </box>
  </row>
</box>

---

# G. 最终研究裁决

虽然你要求的是 A—F，但有必要给整个方案增加一个最终裁决，以明确研发目标。

| 能力 | 当前方案裁决 |
|---|---|
| 每日可验证预测体系 | GO |
| 知识图谱与预测账本 | GO |
| 历史冲击引擎接入预测特征 | GO，限候选研究 |
| 概率预测及多资产因子体系 | GO |
| 每日自动评分和诊断 | GO |
| 单次误差自动确定真实原因 | NOT_ESTABLISHED |
| 每日根据结果自动修改正式模型 | HOLD |
| 两周证明市场预测能力 | NOT_ESTABLISHED |
| 长期独立样本验证 | REQUIRED |
| 直接扩展成自动交易系统 | OUT_OF_SCOPE |

本次研究完成了方法与工程架构设计，核查了主要文献、监管指引和部分开源项目，但没有接入真实行情执行回测，也没有对具体预测模型做样本外验证。因此，所有工程阈值、模型选择和两周计划均属于待冻结的设计建议，而不是实证研究结论。

**我认为这个项目真正值得研究的核心命题是：**

> 在严格的时间信息边界和不可变证据体系下，宏观事件知识、历史类比和市场结构信息，能否持续为简单金融预测基线提供可复算、可证伪、具有样本外稳定性的增量预测能力？

如果最终发现历史类比不能改善每日涨跌预测，却能够显著改善波动率预测、尾部风险估计或特定市场状态下的概率校准，这同样是有价值的研究成果。

系统成功的标准不是每天都能解释市场，而是能够经过长期积累，可靠地分辨：**自己究竟知道什么、不知道什么，以及哪些知识真正改善了未来预测。**
# A. 方法论骨架

## A1. 十条研究原则

| # | 原则 | 文献及依据 |
|---|---|---|
| 01 | **先冻结预测，再观测结果**：预测目标、信息截止时间、评价指标和修改规则必须预注册。 | 【文献】[OSF Preregistration](https://help.osf.io/article/330-create-a-preregistration)，通过带时间戳的只读注册减少事后假设重构。 |
| 02 | **概率预测优先于方向判断**：输出上涨概率及收益分布，而不只输出涨跌。 | 【文献】Gneiting & Raftery, 2007，[Proper Scoring Rules](https://doi.org/10.1198/016214506000001437)。 |
| 03 | **预测能力与概率校准必须分别验证**：方向正确不代表概率估计可靠。 | 【文献】Gneiting et al., 2007，[Calibration and Sharpness](https://doi.org/10.1111/j.1467-9868.2007.00587.x)。 |
| 04 | **严格遵守 Point-in-Time**：只有预测时实际能够取得的信息才允许进入模型。 | 【文献/规范】[ALFRED Real-Time Periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html)，提供宏观数据历史版本查询。 |
| 05 | **按照交易所日历定义预测窗口**：禁止将自然日、交易日、提前收盘日混为一谈。 | 【规范】[NYSE Trading Information](https://www.nyse.com/trade/trading-information)、[Nasdaq Market Schedule](https://www.nasdaq.com/market-activity/stock-market-holiday-schedule)。 |
| 06 | **大盘、板块、个股不是独立预测对象**：需要显式建模共同因子及特异性残差。 | 【文献】Fama & French, 1993，[Common Risk Factors](https://doi.org/10.1016/0304-405X(93)90023-5)。 |
| 07 | **预测层级需要保持结构一致性**：对于具有真实聚合关系的序列，可采用预测协调方法。 | 【文献】Wickramasuriya et al., 2019，[MinT Forecast Reconciliation](https://doi.org/10.1080/01621459.2018.1448825)。 |
| 08 | **必须采用样本外滚动评价**：不能随机切分金融时间序列后宣称具有真实预测能力。 | 【文献】[Forecasting: Principles and Practice](https://otexts.com/fpp3/tscv.html)，Rolling Forecast Origin。 |
| 09 | **预测必须与简单基线竞争**：复杂模型只有在样本外持续超越基线才有增值证据。 | 【文献】Welch & Goyal, 2008，[Equity Premium Prediction](https://doi.org/10.1093/rfs/hhm014)；2024 年[扩展复审](https://doi.org/10.1093/rfs/hhae044)。 |
| 10 | **研究发现与确认性检验必须分离**：每日发现的规律不能在发现该规律的同一批数据上获得确认。 | 【文献】Bailey et al., 2017，[The Probability of Backtest Overfitting](https://escholarship.org/uc/item/4w1110bb)。 |

其中，第 9 条尤其重要。Welch 和 Goyal 的研究发现，大量金融预测变量在样本外表现不佳、稳定性不足。2024 年的扩展研究又重新审查了后续论文中的预测变量。这些研究并不是针对你的日内预测任务，但足以说明为什么复杂度本身不能作为预测能力的证据。<Cite refs={["turn153252search5","turn153252search20"]}/>

---

## A2. 首先冻结预测目标

这是整个系统第一个需要解决的问题。

07:30 ET 发出的预测，究竟是预测今日相对昨日的收盘收益，还是预测今日开盘后的收益？

| 目标 | 公式 | 研究用途 |
|---|---|---|
| Close-to-Close | \(C_t/C_{t-1}-1\) | 预测当日整体涨跌 |
| Open-to-Close | \(C_t/O_t-1\) | 预测正常交易时段表现 |
| Overnight Gap | \(O_t/C_{t-1}-1\) | 预测开盘跳空 |
| Relative Return | \(r_{i,t}-\beta_i r_{m,t}\) | 预测超越共同市场因子的部分 |
| Close-to-Cutoff | \(C_t/P_{07:30}-1\) | 预测发报之后的价格变化，要求可靠盘前报价 |

**【工程】建议 V0.1 的主目标采用 Close-to-Close，辅助目标采用 Open-to-Close 和 Overnight Gap。**

原因是你已有日线数据资产，实施成本最低；同时，拆分隔夜和日内收益可以避免把已经反映在盘前价格中的变化误认为预测能力。

需要注意，两部分收益的精确关系是：

\[
1+r_{CC}=(1+r_{ON})(1+r_{OC})
\]

如果采用对数收益，则可以直接相加。

未来取得可靠的盘前行情授权后，再增加 Close-to-Cutoff 目标。不同目标不得共用同一成绩单。

---

## A3. 预测输出规范

一句自然语言预测可以保留，但不能将其作为唯一预测记录。

<card gap={3}>
  <caption>模拟预测记录 · 非真实市场预测</caption>
  <row align="center">
    <title size="lg">SPX</title>
    <spacer/>
    <text color="secondary" size="sm">07:30 ET · H0_CLOSE</text>
  </row>
  <grid columns={2}>
    <grid-item>
      <caption>上涨概率</caption>
      <title size="2xl" color="success" tabularNums={true}>58%</title>
    </grid-item>
    <grid-item>
      <caption>预期收益</caption>
      <title size="2xl" tabularNums={true}>+0.18%</title>
    </grid-item>
  </grid>
  <box gap={1}>
    <row>
      <caption>上涨 58%</caption>
      <spacer/>
      <caption>非上涨 42%</caption>
    </row>
    <box height={12} radius="full" direction="row" clip={true} gap={0}>
      <box background="#45996b" width="58%"/>
      <box background="#94a3b8" flex={1}/>
    </box>
  </box>
  <svg viewBox="0 0 320 113" width="100%">
    <rect x="40" y="16" width="248" height="30" rx="4" fill="#64748b" opacity=".12"/>
    <rect x="113" y="16" width="106" height="30" rx="3" fill="#64748b" opacity=".24"/>
    <line x1="22" y1="66" x2="304" y2="66" stroke="currentColor" opacity=".35"/>
    <line x1="151" y1="8" x2="151" y2="71" stroke="currentColor" strokeDasharray="3 3" opacity=".55"/>
    <line x1="167" y1="12" x2="167" y2="51" stroke="#45996b" strokeWidth="2.5"/>
    <circle cx="167" cy="31" r="4" fill="#45996b"/>
    {#each [{x:40,t:"−1.2%"},{x:113,t:"−0.4%"},{x:151,t:"0"},{x:219,t:"+0.7%"},{x:288,t:"+1.4%"}] as a}
      <line x1={a.x} x2={a.x} y1="63" y2="70" stroke="currentColor" opacity=".6"/>
      <text x={a.x} y="84" fontSize="10" fill="currentColor" textAnchor="middle">{a.t}</text>
    {/each}
    <text x="160" y="104" fontSize="10" fill="currentColor" textAnchor="middle">预测收益分布：外层80%区间，内层50%区间</text>
  </svg>
  <divider/>
  <text size="sm">研究模型倾向小幅上涨，但预测区间跨越零点，方向不确定性仍然较高；历史冲击证据及待公布宏观数据均已记录。</text>
  <caption>概率、期望值和区间均为演示数据，不代表已经验证的模型能力。</caption>
</card>

底层结构化字段：

| 字段 | 含义 |
|---|---|
| `p_up` | \(P(r>0)\) |
| `expected_return` | 预测期望收益 |
| `q10/q25/q50/q75/q90` | 预测分位数 |
| `distribution_ref` | 完整预测分布或模拟样本引用 |
| `target_id` | 预测目标及收益定义 |
| `evidence_grade` | 历史证据质量 |
| `calibration_status` | 概率校准验证状态 |
| `uncertainty_flags` | 已知不确定性 |
| `forecast_text` | 自动生成的一句话预测 |
| `prediction_status` | MODEL / BASELINE_ONLY / ABSTAIN |

特别需要区分三种概念：

- **预测概率**：模型认为某事件发生的概率。
- **证据质量**：当前历史资料及可比性是否充分。
- **校准状态**：模型长期输出的概率是否与实际频率一致。

三者不能合并成一个所谓的“AI 置信度”。

---

## A4. 预测评分体系

【文献】严格适当评分规则能够鼓励预测者如实表达其概率分布，而不是通过随意提高或压低置信度获得虚假优势。<Cite refs={["turn598180search25","turn532152search22"]}/>

设 \(y_t=1\) 表示实际上涨，否则为 0；预测上涨概率为 \(p_t\)。

| 指标 | 公式 | 角色 |
|---|---|---|
| Brier Score | \(\frac1N\sum(p_t-y_t)^2\) | **主指标** |
| Log Loss | \(-\frac1N\sum[y_t\ln p_t+(1-y_t)\ln(1-p_t)]\) | 高置信错误惩罚 |
| Direction Accuracy | \(\frac1N\sum\mathbf1(\hat y_t=y_t)\) | 辅助方向准确率 |
| MAE | \(\frac1N\sum|r_t-\hat r_t|\) | 点预测误差 |
| RMSE | \(\sqrt{\frac1N\sum(r_t-\hat r_t)^2}\) | 大误差敏感指标 |
| CRPS | 见下式 | 完整分布评价 |
| Interval Coverage | 实际值进入区间的比例 | 区间校准 |
| Interval Width | 预测区间平均宽度 | 预测信息量辅助指标 |

CRPS：

\[
CRPS(F,y)=\int_{-\infty}^{+\infty}
\left(F(z)-\mathbf1\{y\le z\}\right)^2 dz
\]

V0.1 建议将 Brier Score 冻结为主要确认性指标，其余作为诊断指标；Log Loss 使用事前冻结的概率范围，例如 `[0.01, 0.99]`，并记录原始输出和最终概率。

### 为什么方向准确率不能作为主要指标？

{@body const [prob,setProb]=DIL.useState(70)}
{@body const [up,setUp]=DIL.useState("up")}
{@body const p=prob/100}
{@body const y=up==="up"?1:0}
<card gap={3}>
  <title>概率预测评分模拟器</title>
  <row align="center">
    <text color="secondary" size="sm">预测上涨概率</text>
    <spacer/>
    <title size="xl" tabularNums={true}>{prob}%</title>
  </row>
  <slider min={1} max={99} step={1} value={prob} onChange={setProb} marks={[{"value":1,"label":"1%"},{"value":50,"label":"50%"},{"value":99,"label":"99%"}]}/>
  <segmented-control value={up} onChange={setUp} options={[{"label":"实际上涨","value":"up"},{"label":"实际未上涨","value":"down"}]}/>
  <divider/>
  <grid columns={3}>
    <grid-item>
      <caption>Brier Score</caption>
      <title size="xl" tabularNums={true}>{((p-y)**2).toFixed(4)}</title>
    </grid-item>
    <grid-item>
      <caption>Log Loss</caption>
      <title size="xl" tabularNums={true}>{(-Math.log(y?p:1-p)).toFixed(4)}</title>
    </grid-item>
    <grid-item>
      <caption>方向命中</caption>
      <title size="xl" color={(p>0.5?1:0)===y?"success":"danger"}>{(p>0.5?1:0)===y?"正确":"错误"}</title>
    </grid-item>
  </grid>
  <box gap={1}>
    <row>
      <caption>模型 Brier 损失</caption>
      <spacer/>
      <caption>{((p-y)**2).toFixed(3)}</caption>
    </row>
    <box background="surface-tertiary" height={9} radius="full" clip={true}>
      <box background="#64748b" height={9} width={`${100*(p-y)**2}%`} radius="full"/>
    </box>
    <row>
      <caption>50% 概率基线损失</caption>
      <spacer/>
      <caption>0.250</caption>
    </row>
    <box background="surface-tertiary" height={9} radius="full" clip={true}>
      <box background="#94a3b8" height={9} width="25%" radius="full"/>
    </box>
  </box>
  <caption>调整概率和实际结果，可以看到概率过度自信造成的损失。评分越低越好。</caption>
</card>

预测上涨概率为 51% 和 99%，如果实际下跌，两者方向准确率均为零，但错误性质完全不同。

长期研究需要能够惩罚第二种情况，而不是只统计猜对了多少次。

### 概率校准

<card gap={2}>
  <title>Calibration Curve（示意）</title>
  <svg viewBox="0 0 330 255" width="100%">
    {#each [0,0.2,0.4,0.6,0.8,1] as v}
      <line x1="45" x2="305" y1={210-190*v} y2={210-190*v} stroke="currentColor" opacity=".09"/>
      <text x="35" y={214-190*v} textAnchor="end" fontSize="10" fill="currentColor">{Math.round(v*100)}%</text>
      <text x={45+260*v} y="225" textAnchor="middle" fontSize="10" fill="currentColor">{Math.round(v*100)}%</text>
    {/each}
    <line x1="45" x2="305" y1="210" y2="20" stroke="#94a3b8" strokeDasharray="5 4" strokeWidth="1.8"/>
    <path d="M71 179.6 L123 147.3 L175 120.7 L227 99.8 L279 84.6" stroke="#d97706" strokeWidth="2.4" fill="none"/>
    {#each [[71,179.6],[123,147.3],[175,120.7],[227,99.8],[279,84.6]] as q}
      <circle cx={q[0]} cy={q[1]} r="4.2" fill="#d97706"/>
    {/each}
    <path d="M45 20 V210 H305" fill="none" stroke="currentColor" opacity=".6"/>
    <text x="176" y="246" textAnchor="middle" fill="currentColor" fontSize="11">预测上涨概率</text>
    <text x="12" y="115" transform="rotate(-90 12 115)" textAnchor="middle" fill="currentColor" fontSize="11">实际上涨频率</text>
  </svg>
  <row justify="center" gap={4}>
    <row gap={1}><box size="10px" background="#94a3b8" radius="sm"/><caption>理想校准</caption></row>
    <row gap={1}><box size="10px" background="#d97706" radius="sm"/><caption>示意模型</caption></row>
  </row>
  <caption>例如，模型长期预测90%上涨的样本，实际仅约66%上涨，意味着模型过度自信。</caption>
</card>

【工程】初期采用五个固定概率分箱，单箱不足 30 个有效观测时标记 `INSUFFICIENT_SAMPLE`。即使超过 30 个观测，也应提供不确定性区间，并考虑时间和资产之间的依赖性。

不应因为十几次预测的校准曲线不理想就立即做概率校准训练。

---

## A5. 07:30 ET 信息边界

这个时间点存在非常值得关注的研究价值：**大量重要信息恰好在预测发出之后才公布。**

BLS 的主要经济指标通常在 08:30 ET 发布，EIA 的周度石油报告一般在周三 10:30 ET 发布，均晚于你的预测截止时间。<Cite refs={["turn759361search3","turn542775search2"]}/>

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 330 155" width="100%">
    <rect x="12" y="48" width="63" height="25" rx="3" fill="#16a34a" opacity=".16"/>
    <rect x="75" y="48" width="243" height="25" rx="3" fill="#d97706" opacity=".12"/>
    <line x1="12" x2="318" y1="61" y2="61" stroke="currentColor" opacity=".4"/>
    {#each [{x:75,a:"07:30",b:"预测冻结",top:true},{x:103,a:"08:30",b:"宏观公布",top:false},{x:131,a:"09:30",b:"开盘",top:true},{x:159,a:"10:30",b:"EIA示例",top:false},{x:270,a:"14:30",b:"盘中事件",top:true},{x:312,a:"16:00",b:"收盘",top:false}] as m}
      <line x1={m.x} x2={m.x} y1={m.top?34:62} y2={m.top?61:91} stroke={m.x===75?"#16a34a":"currentColor"} opacity=".7"/>
      <circle cx={m.x} cy="61" r={m.x===75?5:3} fill={m.x===75?"#16a34a":"#64748b"}/>
      <text x={m.x} y={m.top?17:104} textAnchor="middle" fontSize="11" fontWeight="600" fill="currentColor">{m.a}</text>
      <text x={m.x} y={m.top?29:117} textAnchor="middle" fontSize="9" fill="currentColor">{m.b}</text>
    {/each}
    <text x="42" y="140" textAnchor="middle" fontSize="10" fill="#16a34a">可用信息</text>
    <text x="195" y="140" textAnchor="middle" fontSize="10" fill="#b7791f">预测之后发生的信息：只允许用于结果诊断</text>
  </svg>
  <caption>正常交易日示意；具体事件时间和收盘时间由交易日历及官方发布日程决定。</caption>
</box>

【工程】需要同时记录以下时间：

| 时间字段 | 定义 |
|---|---|
| `event_time` | 事件实际发生时间 |
| `published_at` | 来源正式发布时间 |
| `first_seen_at` | 系统首次取得该信息的时间 |
| `available_at` | 该版本数据可供模型使用的时间 |
| `cutoff_at` | 预测信息截止时间 |
| `committed_at` | 预测账本实际提交时间 |
| `horizon_end_at` | 预测结果观察窗口结束时间 |

关键准入条件：

\[
\max(published\_at,available\_at,first\_seen\_at)
\le cutoff\_at
\]

预测本身也必须在约定的 07:30 前完成提交。因此，可在 07:25 冻结输入，预留五分钟完成计算与提交，明确记录这一信息延迟。

对于 08:30 尚未公布的 CPI，允许使用：

- 已知发布时间；
- 当时已取得的市场预期；
- 历史 surprise 分布；
- 事前定义的条件情景。

不允许使用实际公布值、发布后的新闻解释或者修订后的共识数据。

如果以后增加 08:35 更新预测，它必须是新的 `forecast_origin`，不能覆盖 07:30 原记录。

时区全部采用 `America/New_York` 配合 UTC 存储。北京时间对应冬令时 20:30、夏令时 19:30，不能写死北京时间执行。

---

## A6. 多资产预测架构

第一版采用固定核心研究池。

| 层级 | 资产 | 数量 |
|---|---|---:|
| L1 市场 | SPX、NDX | 2 |
| L2 板块 | XLK、XLF、XLE、XLV、XLY、XLP、XLI、XLB、XLU、XLRE、XLC | 11 |
| L3 个股 | AAPL、MSFT、NVDA、AMZN、GOOGL、META、TSLA | 7 |
| L4 扩展池 | 事前登记的持仓或其他研究对象 | 动态 |

11 个板块 ETF 已与 State Street 官方产品分类核对。<Cite ref="turn542775search3"/>

SPY、QQQ 可以作为额外的因子代理或基线资产，但不能与 SPX、NDX 的实际收益标签混用。

### 推荐：市场因子—板块因子—个股残差

<box border radius="lg" padding={3}>
  <svg viewBox="0 0 340 222" width="100%">
    <rect x="102" y="8" width="136" height="36" rx="6" fill="#64748b" fillOpacity=".13" stroke="#64748b"/>
    <text x="170" y="30" textAnchor="middle" fontSize="12" fontWeight="600" fill="currentColor">共同市场因子</text>
    <path d="M170 44 V59 M53 59 H287 M53 59 V76 M170 59 V76 M287 59 V76" fill="none" stroke="currentColor" opacity=".4"/>
    {#each [{x:7,n:"科技 XLK"},{x:124,n:"可选消费 XLY"},{x:241,n:"通信 XLC"}] as s}
      <rect x={s.x} y="76" width="92" height="38" rx="5" fill="#2563eb" fillOpacity=".08" stroke="#64748b"/>
      <text x={s.x+46} y="99" textAnchor="middle" fontSize="11" fill="currentColor">{s.n}</text>
      <line x1={s.x+46} x2={s.x+46} y1="114" y2="136" stroke="currentColor" opacity=".4"/>
    {/each}
    {#each [{x:7,n:"MSFT · NVDA",m:"AAPL"},{x:124,n:"AMZN",m:"TSLA"},{x:241,n:"GOOGL",m:"META"}] as s}
      <rect x={s.x} y="136" width="92" height="48" rx="5" fill="#64748b" fillOpacity=".08" stroke="#64748b"/>
      <text x={s.x+46} y="155" textAnchor="middle" fontSize="10" fill="currentColor">{s.n}</text>
      <text x={s.x+46} y="170" textAnchor="middle" fontSize="10" fill="currentColor">{s.m}</text>
    {/each}
    <text x="170" y="208" textAnchor="middle" fill="currentColor" fontSize="11">个股预测 = 共同因子贡献 + 特异性贡献</text>
  </svg>
  <caption>选取三个板块示意，完整系统覆盖11个板块；这是因子依赖结构，不是严格的指数成分加总树。</caption>
</box>

对于板块：

\[
r_{s,t}=\alpha_s+\beta_s r_{m,t}+u_{s,t}
\]

对于个股：

\[
r_{i,t}=\alpha_i+\beta_{i,m}r_{m,t}
+\beta_{i,s}u_{s,t}+\epsilon_{i,t}
\]

其中 \(u_s\) 是剔除市场共同因子后的板块收益。

【工程】初始参数建议：

| 参数 | V0.1 推荐值 |
|---|---:|
| Beta 估计窗口 | 252 个历史交易日 |
| 最低有效观测 | 126 |
| 短窗口敏感性诊断 | 63 个交易日 |
| Beta 更新频率 | 每周，按冻结规则执行 |
| 估计方法 | OLS 基线，Ridge 候选 |
| 协方差处理 | 收缩估计 |
| 预测分布 | Student-t 或历史残差联合抽样 |
| 独立个股新闻修正 | 初期仅作为候选模型 |

必须联合生成市场、板块和个股情景，不能把各层概率独立相乘。

MinT 的确适用于有数学聚合约束的层级预测，但 SPX、NDX、11 个 ETF 与 MAG7 存在重叠、跟踪误差、权重变化和非完整覆盖等问题，不能直接强制加总。<Cite refs={["turn532152search4","turn532152search8"]}/>

---

## A7. 现有历史冲击引擎如何进入预测体系

建议完整保留现有的四种可比性状态。

| 历史证据状态 | 新预测引擎的处理 |
|---|---|
| `CLEAN` | 允许生成历史事件特征 |
| `WEAKER_MIXED` | 作为单独候选特征，默认不影响主模型 |
| `NOT_COMPARABLE` | 禁止作为同类历史证据使用 |
| `REQUIRED_VERIFICATION_NOT_RUN` | Fail-closed，禁止进入预测特征 |

但历史引擎的最小样本门槛，**不能直接成为预测引擎的最小样本门槛**。

例如，历史事件只有三次，其中三次上涨，不能直接输出 100% 上涨概率。即使采用均匀先验的 Beta-Binomial 简单估计：

\[
p\mid data\sim Beta(1+3,1+0)
\]

后验均值也只是 80%，95% 可信区间约为 40%—99%。

这仍然依赖事件可交换性及先验假设，并没有证明当前事件的真实预测概率。

### 建议建立四个竞争模型

| 模型 | 输入 | 用途 |
|---|---|---|
| M0 | 历史上涨频率、零收益等简单基线 | 最低能力门槛 |
| M1 | 行情、波动率、市场因子 | 传统量化模型 |
| M2 | M1 + 宏观事件特征 | 检验宏观增值 |
| M3 | M2 + 历史 Episode + 新闻结构化特征 | 检验现有知识引擎的增值 |

研究重点不应该只是 M3 的准确率，而是：

\[
\Delta L=L(M2)-L(M3)
\]

如果 M3 长期不能超越 M2，说明历史事件知识引擎虽然可能具有解释和检索价值，但暂未证明其预测增值。

这一结论对于整个项目非常重要：**知识价值与预测价值必须独立评价。**

---

# B. 知识图谱与事件存储 Schema

## B1. 架构选择

【工程】建议初期采用：

| 技术 | 职责 |
|---|---|
| SQLite | 权威预测账本、状态、实体和边关系 |
| Parquet | 行情、特征矩阵、历史收益与批量评分 |
| 内容寻址文件存储 | 原始新闻证据、数据快照、模型文件 |
| MLflow | 实验追踪、模型版本与候选模型注册 |
| NetworkX / RDF 导出 | 知识图谱查询和交换 |
| Neo4j | 后续图谱规模与查询需求增加后再评估 |

第一阶段不必引入复杂图数据库。知识图谱是语义关系层，预测账本才是事实权威层。

推荐参照 [W3C PROV-O](https://www.w3.org/TR/prov-o/) 的 Entity、Activity、Agent 以及派生关系设计证据追溯。<Cite ref="turn759361search4"/>

## B2. 核心实体

| Entity | 关键字段 |
|---|---|
| `event` | `event_id`, `event_type`, `entity_id`, `event_time`, `published_at`, `first_seen_at`, `source_ref`, `surprise_value`, `surprise_unit`, `event_version` |
| `episode` | `episode_id`, `anchor_event_id`, `horizon_id`, `cohort_hash`, `comparability_status`, `regime_id`, `sample_n`, `q25`, `q50`, `q75` |
| `asset` | `asset_id`, `symbol`, `issuer_id`, `asset_type`, `exchange`, `currency`, `listing_valid_from`, `listing_valid_to` |
| `sector` | `sector_id`, `classification_system`, `classification_version`, `sector_code`, `proxy_asset_id` |
| `prediction` | `prediction_id`, `asset_id`, `target_id`, `origin_at`, `p_up`, `expected_return`, `distribution_ref`, `model_version`, `protocol_hash`, `input_hash` |
| `outcome` | `outcome_id`, `asset_id`, `target_id`, `horizon_end_at`, `open_price`, `close_price`, `actual_return`, `price_basis`, `source_hash`, `revision_id` |
| `attribution` | `attribution_id`, `prediction_id`, `outcome_id`, `reason_code`, `evidence_ref`, `counterfactual_delta_loss`, `status`, `reviewer_id` |
| `regime` | `regime_id`, `regime_definition_version`, `as_of_at`, `state_probabilities`, `feature_hash`, `classification_status` |

另外八个基础实体也建议纳入：

| Entity | 职责 |
|---|---|
| `source_artifact` | 原始证据快照 |
| `feature_snapshot` | 预测时点冻结特征 |
| `universe_snapshot` | 预测资产池及纳入规则 |
| `forecast_slot` | 应当产生预测的任务清单 |
| `protocol` | 预注册研究合同 |
| `model_version` | 模型、训练数据和代码版本 |
| `score` | 预测与实际结果的可复算评价 |
| `hypothesis` | 从归因产生的待验证经验 |

## B3. 知识关系链

<box border radius="lg" padding={3}>
  <svg viewBox="0 0 340 332" width="100%">
    {#each [{x:8,y:8,w:100,n:"Event"},{x:120,y:8,w:100,n:"Episode"},{x:232,y:8,w:100,n:"Regime"},{x:100,y:70,w:140,n:"FeatureSnapshot"},{x:100,y:129,w:140,n:"Prediction"},{x:8,y:129,w:76,n:"Asset"},{x:256,y:129,w:76,n:"Outcome"},{x:100,y:188,w:140,n:"Attribution"},{x:100,y:247,w:140,n:"Hypothesis"},{x:100,y:300,w:140,n:"ValidatedRule"}] as a}
      <rect x={a.x} y={a.y} width={a.w} height="30" rx="5" fill={["Prediction","ValidatedRule"].includes(a.n)?"#2563eb":"#64748b"} fillOpacity=".10" stroke="#64748b"/>
      <text x={a.x+a.w/2} y={a.y+19} fontSize="11" fontWeight="500" textAnchor="middle" fill="currentColor">{a.n}</text>
    {/each}
    <g stroke="currentColor" strokeWidth="1.1" opacity=".45" fill="none">
      <path d="M58 38 V53 H170 V70 M170 38 V70 M282 38 V53 H170"/>
      <path d="M170 100 V129 M84 144 H100 M240 144 H256 M170 159 V188 M294 159 V203 H240 M170 218 V247 M170 277 V300"/>
      <path d="M166 123 L170 129 L174 123 M166 182 L170 188 L174 182 M166 241 L170 247 L174 241 M166 294 L170 300 L174 294"/>
    </g>
    <g fill="currentColor" fontSize="9">
      <text x="178" y="116">used</text>
      <text x="178" y="175">evaluated_by</text>
      <text x="178" y="235">suggests</text>
      <text x="178" y="291">confirmed_by</text>
    </g>
  </svg>
  <caption>只有通过独立样本验证的假设才能成为正式可复用规则。归因不能直接生成已确认知识。</caption>
</box>

例如，知识图谱可以回答：

> 哪些 FOMC 类事件在高波动状态下出现过错误预测？错误究竟源于市场因子预测、新闻输入还是事件可比性？修正后是否在未来样本中确实改善了成绩？

但不能因为图谱中某个新闻事件连接到了某次价格下跌，就把边的语义标记为 `CAUSES`。

建议使用 `ASSOCIATED_WITH`、`USED_AS_EVIDENCE`、`DIAGNOSTIC_SUPPORT` 等弱语义关系。

## B4. 双时间与不可变追加

必须区分：

| 时间轴 | 作用 |
|---|---|
| Valid Time | 该事实所描述的现实有效时间 |
| Transaction Time | 系统知道并记录该事实的时间 |

每个可修订事实至少记录：

```text
valid_from
valid_to
recorded_at
supersedes_id
source_version
payload_hash
```

例如，某次宏观数据对应 11 月经济活动，但 12 月发布，次年又发生修订。

历史重放时，必须返回当时所知版本，而不是今天看到的最终值。

ALFRED 可以帮助恢复宏观数据的历史版本，不过其日期级 vintage 本身未必足够证明某个值在当日 07:30 已可取得，还需要配合正式发布时间和数据可用性记录。<Cite ref="turn153252search1"/>

## B5. 预注册与预测账本哈希

建议至少冻结五种哈希：

| Hash | 对应对象 |
|---|---|
| `protocol_hash` | 研究合同、指标、门槛、假设 |
| `input_hash` | 预测使用的数据和证据 |
| `model_hash` | 模型参数、代码、提示词、配置 |
| `universe_hash` | 当日完整研究资产池 |
| `prediction_hash` | 实际提交的预测字节 |

每日账本继续构造链式哈希：

\[
H_t=SHA256(H_{t-1}\Vert payload_t)
\]

序列化使用固定规范，例如 [RFC 8785 JSON Canonicalization Scheme](https://www.rfc-editor.org/rfc/rfc8785)。

但必须明确：**本地哈希只能验证内容一致性，不能单独证明预测确实在收盘前存在。**

需要同时使用独立时间戳、远程追加记录或具备保留策略的存储服务。只保存本地 SQLite 和 Git 提交日期仍然存在事后重建账本的可能。

---

# C. 收盘验证与误差归因

## C1. 预测任务与实现结果的状态机

最重要的设计之一，是在生成预测前先生成应预测清单 `forecast_slot`。

否则系统可能在某天判断困难时不输出预测，最终只统计容易预测的日期。

| 状态 | 含义 |
|---|---|
| `EXPECTED` | 当日应预测对象 |
| `COMMITTED` | 预测及时写入冻结账本 |
| `LATE` | 超过预测截止时间 |
| `MISSING` | 预测缺失 |
| `ABSTAIN` | 明确拒绝给出模型预测 |
| `HORIZON_PENDING` | 收益窗口未结束 |
| `AWAITING_DATA` | 窗口已结束，但行情未取得 |
| `OUTCOME_VERIFIED` | 实际结果通过校验 |
| `SCORED` | 评价完成 |
| `OUTCOME_REVISED` | 行情发生后续修订 |

研究预测不需要交易意义上的订单成交 `fill`。建议拆分为 `forecast_filled`、`outcome_available` 和 `outcome_verified`。

核心运营指标：

\[
ForecastCoverage=\frac{N_{committed}}{N_{expected}}
\]

\[
OutcomeCoverage=\frac{N_{verified}}{N_{matured}}
\]

两周工程验收可以采用以下阈值，但它们不属于统计能力门槛。

| 指标 | 建议门槛 |
|---|---:|
| 预测迟到或回填为正常预测 | 0 |
| 预测覆盖率 | ≥98% |
| 成熟结果验证覆盖率 | ≥99% |
| 原始预测修改次数 | 0 |
| 时间泄漏违规次数 | 0 |
| 同一输入重复运行的评分差异 | 0 |
| 每个异常是否有明确记录 | 100% |

拒绝预测也需要单独报告，防止覆盖率被选择性改善。

建议同时建立两套评价结果：模型在实际发出预测的子集表现，以及完整资产池上采用事前冻结基线兜底后的系统表现。

---

## C2. 何时算实际结果已经实现？

\[
Matured=\mathbf1(now\ge horizon\_end)
\]

但 `Matured` 不代表 `Verified`。

正常交易日 16:00 后，可以进入结果采集阶段；如果行情源还未完成数据更新，状态仍然是 `AWAITING_DATA`。

需要校验：

| 检查项 | 判定 |
|---|---|
| 交易日期 | 与目标交易日一致 |
| 实际收盘时间 | 与交易所日历一致 |
| 行情完整性 | 所需 Open/Close 均存在 |
| 价格口径 | 与预测目标预注册口径一致 |
| 公司行为 | 拆股、分红等已按规则处理 |
| 异常值 | 超出阈值时进入复核而非自动删除 |
| 数据版本 | 保存初始及后续修订记录 |

不允许将未完成 horizon 当作预测失败。

也不允许使用今天下载的复权历史序列去覆盖此前保存的 point-in-time 行情快照。

---

## C3. 误差归因分类树

这里需要对你最初提出的“模型错 / 输入错 / 事件不可比 / 纯噪声”做一个关键修正：

**单次预测误差不能完整识别其真实原因。纯噪声通常不是可以通过一天数据证明的类别。**

建议建立如下诊断树。

<box border radius="lg" padding={3} gap={2}>
  <row justify="center">
    <box border radius="md" padding={2} width="82%" align="center">
      **预测误差或异常评分**
    </box>
  </row>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  {#each [{q:"实际收益及数据口径正确？",a:"OUTCOME_ERROR",detail:"结果标签或行情错误"},{q:"盘前输入是否正确、完整且可用？",a:"INPUT_ERROR",detail:"输入值、时间或版本错误"},{q:"新闻及事件身份正确？",a:"EVENT_IDENTITY_ERROR",detail:"主体、方向、单位或事件识别错误"},{q:"历史可比性门执行正确？",a:"COMPARABILITY_ERROR",detail:"匹配或门禁实现缺陷"},{q:"是否存在截点后的新增信息？",a:"POST_CUTOFF_SHOCK",detail:"记录信息创新，不自动豁免模型"},{q:"能否复现模型结构或实现缺陷？",a:"MODEL_DEFECT",detail:"代码错误或可复现的模型问题"}] as n}
    <row align="center" gap={1}>
      <box flex={5} border radius="md" padding={2}>
        <text weight="medium" size="sm">{n.q}</text>
      </box>
      <col flex={1} align="center" gap={0}>
        <caption>{n.a==="POST_CUTOFF_SHOCK"||n.a==="MODEL_DEFECT"?"是":"否"}</caption>
        <icon name="arrow-right" color="secondary" size="sm"/>
      </col>
      <box flex={5} background="surface-secondary" radius="md" padding={2} gap={1}>
        <text size="xs" weight="medium">{n.a}</text>
        <caption>{n.detail}</caption>
      </box>
    </row>
    <row gap={1}>
      <box flex={5} align="center" gap={0}>
        <caption>{n.a==="POST_CUTOFF_SHOCK"||n.a==="MODEL_DEFECT"?"否":"是"}</caption>
        <icon name="arrow-down" color="secondary" size="sm"/>
      </box>
      <box flex={6}/>
    </row>
  {/each}
  <row>
    <box flex={5} border radius="md" padding={2} gap={1}>
      **UNEXPLAINED**

      <caption>保留未解释残差，等待跨样本检验。</caption>
    </box>
    <box flex={6}/>
  </row>
  <caption>这是诊断顺序，不是互斥的因果证明。一个预测允许附加多个诊断标签。</caption>
</box>

### 归因裁决规则

| 归因 | 最低证据要求 | 是否可立即修复 |
|---|---|---|
| `OUTCOME_ERROR` | 行情、日期或收益公式存在可复现错误 | 是 |
| `INPUT_ERROR` | 截止前已可用数据与实际输入不一致 | 是 |
| `EVENT_IDENTITY_ERROR` | 来源证实事件身份、主体或数值识别错误 | 是 |
| `COMPARABILITY_ERROR` | 冻结门禁被错误执行或必要条件缺失 | 是 |
| `POST_CUTOFF_SHOCK` | 证实新信息发生于预测之后 | 否 |
| `MODEL_DEFECT` | 代码错误或可复现的模型违约 | 是 |
| `MODEL_MISSPECIFICATION_CANDIDATE` | 多次出现同类结构性残差 | 需验证 |
| `REGIME_CHANGE_SUSPECTED` | 预注册漂移检测条件触发 | 需验证 |
| `CONSISTENT_WITH_NOISE` | 残差与既定预测分布相容 | 不修复 |
| `UNEXPLAINED` | 暂无充分证据完成归因 | 不修复 |

尤其注意：

一个实际结果落在预测 80% 区间之外，不一定意味着模型错误。一个校准正确的模型也应当有大约 20% 的结果落在区间之外。

新增盘中新闻可以解释当日为什么难以预测，但不能把这一天从模型评分中删除。

## C4. 用反事实重放辅助归因

【工程】当出现输入错误时，可以做冻结模型的反事实重放：

\[
\Delta L_{input}
=L(F(x_{original}),y)
-L(F(x_{corrected}),y)
\]

如果修复输入后误差下降，可以说明该次输入错误与评分变化有关。

但必须区分两种重放：

| Replay | 可用数据 | 证据意义 |
|---|---|---|
| `ASOF_CORRECTED_REPLAY` | 截止前真实可用、但原模型未正确使用的信息 | 工程修复价值 |
| `HINDSIGHT_ORACLE_REPLAY` | 截止后才取得的信息 | 事后诊断，非可实现预测能力 |

两类重放均不得替换原始成绩。

---

## C5. 基线体系

你提出的三项基线全部值得保留，但还需要增加最朴素的基线。

| ID | 基线 | 定义 |
|---|---|---|
| B0 | 零收益 | \(\hat r_t=0\) |
| B1 | 昨日收益延续 | \(\hat r_t=r_{t-1}\) |
| B2 | 均值回复 | \(\hat r_t=\mu-\kappa(r_{t-1}-\mu)\) |
| B3 | 市场 Beta | \(\hat r_{s,t}=\alpha_s+\beta_s\hat r_{SPY,t}\) |
| B4 | 历史均值 | \(\hat r_t=\bar r_{past}\) |
| B5 | 历史上涨频率 | \(\hat p_t=(n_{up}+1)/(n+2)\) |
| B6 | 无信息概率 | \(\hat p_t=0.5\) |

【工程】B5 建议作为主要 Brier Score 基线，采用截至上一交易日的 252 日滚动窗口；B1/B2/B3 的点预测使用历史样本外残差分布转换为概率预测，以便公平比较。

B3 特别容易出现前视：

预测时应使用 SPY 的预测收益，而不是当日 SPY 实际收益。

收盘后可以计算：

\[
u_{s,t}=r_{s,t}-\alpha_s-\beta_s r_{SPY,t}
\]

但它只用于因子诊断。

例如对于某个板块，预测误差可以分解为：

\[
e_s=\beta_s(r_m-\hat r_m)+(u_s-\hat u_s)
\]

从而识别究竟是大盘预测错误向板块传递，还是板块自身的残差预测错误。

这比逐只资产让 LLM 重新解释新闻更具有可复算性。

---

## C6. 评分与升级门禁

建议新增标准化技能分数：

\[
BSS=1-\frac{BS_{model}}{BS_{baseline}}
\]

| Brier Skill Score | 含义 |
|---|---|
| >0 | 优于对应基线 |
| =0 | 与基线一致 |
| 为负 | 不如基线 |

但单纯 BSS 为正，还不能进行版本升级。

建议冻结三条主要研究假设：

| 假设 | 主要检验 |
|---|---|
| H1 | 市场预测模型优于历史上涨频率基线 |
| H2 | 板块因子模型优于简单市场 Beta 基线 |
| H3 | Episode/新闻特征为基础模型提供增量预测能力 |

【工程】初始确认性研究预算设为：

```yaml
family_alpha: 0.05
hypotheses: [H1, H2, H3]
alpha_per_hypothesis: 0.0166666667
alternative: one_sided
power_target: 0.80
primary_metric: brier_loss_difference

minimum_effect:
  relative_brier_skill: 0.02

evaluation:
  unit: trading_session
  method: paired_loss_difference
  sequential_peeking: prohibited
  final_sample_size: power_analysis_required
```

2% Brier Skill 是建议的最低实际效应量，不是文献公认门槛，需要在确认性验证开始前正式签署。

对于每日配对损失差：

\[
d_t=L_{baseline,t}-L_{model,t}
\]

需要检验模型的平均损失改善是否成立。

【文献】可以参考：

- Diebold & Mariano, 1995，[Comparing Predictive Accuracy](https://doi.org/10.1080/07350015.1995.10524599)：比较两个模型的预测损失。
- Giacomini & White, 2006，[Tests of Conditional Predictive Ability](https://doi.org/10.1111/j.1468-0262.2006.00718.x)：考察给定信息条件下的预测能力差异。

这些方法需要根据序列相关性、估计窗口、模型嵌套关系及有效样本量选择适用的推断方案，不能机械套用。<Cite refs={["turn153252search8","turn153252search3"]}/>

对于现阶段，建议交易日级聚合损失、HAC 长期方差估计或经过验证的区块 Bootstrap。

---

# D. 体系迭代与自改进闭环

## D1. 最值得借鉴的七套研究方法

| 方法体系 | 推荐来源 | 对项目的价值 |
|---|---|---|
| M-Competition | [M4 Competition, 2020](https://doi.org/10.1016/j.ijforecast.2019.04.014) | 公共基准、冻结测试集、点预测与区间共同评价 |
| Model Risk Management | [美联储 SR 26-2](https://www.federalreserve.gov/supervisionreg/srletters/SR2602.htm) | 模型治理、验证、使用边界及风险管理 |
| Model Risk Management | [英国 PRA SS1/23](https://www.bankofengland.co.uk/prudential-regulation/publication/2023/may/model-risk-management-principles-for-banks-ss) | 模型登记、独立挑战、持续监督 |
| Probabilistic Forecasting | [Gneiting & Raftery, 2007](https://doi.org/10.1198/016214506000001437) | Brier、Log Loss、CRPS 等适当评分规则 |
| Predictive Ability Testing | [Giacomini & White, 2006](https://doi.org/10.1111/j.1468-0262.2006.00718.x) | 检验真实样本外预测增值 |
| Financial Backtest Overfitting | [Bailey et al., 2017](https://escholarship.org/uc/item/4w1110bb) | 控制候选模型反复试验产生的虚假优势 |
| Sequential Inference | [Howard et al., 2021](https://arxiv.org/abs/1810.08240) | 在相应假设成立时，支持序贯有效的置信区间 |

### 一个重要的监管规范更新

经联网核查，美国美联储、OCC 和 FDIC 已于 **2026 年 4 月 17 日**发布新版模型风险管理指引。

原来的 **SR 11-7 已被 SR 26-2 取代**。英国 SS1/23 也存在 2026 年 4 月更新版本。

因此你的新项目应当引用最新版本，同时保留 SR 11-7 作为历史方法来源。<Cite refs={["turn598180search0","turn542775search1"]}/>

这些是银行监管指引，并不意味着个人量化研究系统直接承担同样的监管义务，但其模型治理原则具有很高借鉴价值。

## D2. 五级知识成熟度

这是我认为你的知识图谱最需要增加的能力之一。

| Level | 状态 | 进入条件 | 是否允许改变正式模型 |
|---|---|---|---|
| K0 | `OBSERVATION` | 观察到一次误差或市场现象 | 否 |
| K1 | `HYPOTHESIS` | 提出可证伪的解释 | 否 |
| K2 | `EXPLORATORY_SUPPORTED` | 探索性样本存在支持 | 否 |
| K3 | `OOS_CONFIRMED` | 独立样本外检验通过 | 可以申请 |
| K4 | `OPERATIONAL_VALIDATED` | 正式运行并通过持续监督 | 是 |

知识图谱中的边也必须携带成熟度。

例如，“高通胀事件中成长股表现与历史模式不同”可以被记录为 K0 或 K1，但未经独立验证不能变成正式预测规则。

这可以防止系统在每天收盘后积累大量貌似合理、实际不可证伪的经验。

## D3. 每日预测到底能积累多少信息？

假设每天预测：

- 2 个指数；
- 11 个板块；
- 7 个个股。

每天产生 20 条预测，一年约产生 5,040 条预测记录。

**但 5,040 条预测记录，不等于 5,040 个独立市场实验。**

<card gap={3}>
  <title>记录规模与有效信息量</title>
  <grid columns={2}>
    <grid-item>
      <caption>一年预测记录</caption>
      <title size="2xl" tabularNums={true}>5,040</title>
    </grid-item>
    <grid-item>
      <caption>一年交易日</caption>
      <title size="2xl" tabularNums={true}>约252</title>
    </grid-item>
  </grid>
  <box gap={1}>
    <caption>原始资产预测记录</caption>
    <box background="#64748b" height={16} width="100%" radius="sm"/>
    <caption>市场共同时间观测</caption>
    <box background="#2563eb" height={16} width="5%" radius="sm"/>
  </box>
  <caption>截面资产可以提供额外信息，但其有效信息量取决于资产相关性和检验目标；独立时间观测不会因资产数量而自动增加。</caption>
</card>

### 截面相关性的影响

【推导】在各资产损失差方差相等、相关性相同的简化假设下，每日有效截面样本量近似为：

\[
N_{eff}=\frac{m}{1+(m-1)\rho}
\]

{@body const [assets,setAssets]=DIL.useState(20)}
{@body const [corr,setCorr]=DIL.useState(0.6)}
{@body const [days,setDays]=DIL.useState(252)}
{@body const neff=assets/(1+(assets-1)*corr)}
<card gap={3}>
  <title>多资产有效样本量估算器</title>
  <row align="center">
    <label>每日预测资产数</label>
    <spacer/>
    **{assets}**
  </row>
  <slider min={1} max={50} step={1} value={assets} onChange={setAssets}/>
  <row align="center">
    <label>资产间平均损失相关性</label>
    <spacer/>
    **{corr.toFixed(2)}**
  </row>
  <slider min={0} max={1} step={0.05} value={corr} onChange={setCorr} marks={[{"value":0,"label":"独立"},{"value":0.5,"label":"中等相关"},{"value":1,"label":"完全相关"}]}/>
  <row align="center">
    <label>交易日数</label>
    <spacer/>
    **{days}**
  </row>
  <slider min={10} max={1000} step={1} value={days} onChange={setDays}/>
  <divider/>
  <grid columns={2}>
    <grid-item>
      <caption>原始预测记录数</caption>
      <title size="xl" tabularNums={true}>{(assets*days).toLocaleString("en-US")}</title>
    </grid-item>
    <grid-item>
      <caption>简化有效样本量</caption>
      <title size="xl" tabularNums={true}>{Math.round(neff*days).toLocaleString("en-US")}</title>
    </grid-item>
    <grid-item>
      <caption>每日有效截面样本</caption>
      <title size="lg" tabularNums={true}>{neff.toFixed(2)}</title>
    </grid-item>
    <grid-item>
      <caption>信息保留比例</caption>
      <title size="lg" tabularNums={true}>{(neff/assets*100).toFixed(1)}%</title>
    </grid-item>
  </grid>
  <box background="surface-tertiary" height={12} radius="full" clip={true}>
    <box background="#64748b" height={12} width={`${neff/assets*100}%`} radius="full"/>
  </box>
  <caption>简化推导，假设交易日之间独立。相关性应当使用实际评分损失差的相关性，而非机械使用股票收益相关性；不能直接用于最终显著性检验。</caption>
</card>

因此，如果主要研究的是宏观冲击对市场预测的增值，统计单位应优先选择交易日或独立事件 episode，而不是资产—交易日记录。

### 单条方向预测的信息量上限

【推导】对于一个二元涨跌结果：

\[
H(Y)\le1\ \text{bit}
\]

一天只有一个市场方向结果，因此至多揭示一个二元结果的信息量。

如果方向对称，预测正确率为 55%，且预测错误具有对称性，则简化二元信道的信息量为：

\[
I=1-H_2(0.55)\approx0.0072\ \text{bit}
\]

| 假设方向准确率 | 每次方向预测的信息量 |
|---:|---:|
| 50% | 0 bit |
| 52% | 0.0012 bit |
| 55% | 0.0072 bit |
| 60% | 0.0290 bit |
| 65% | 0.0659 bit |
| 70% | 0.1187 bit |

这是简化对称二元模型的理论结果，不是金融市场实测信息量，也不适用于完整连续收益预测。

其研究意义在于：每天只记录一句涨跌判断，会丢掉大量关于置信度、幅度、尾部风险及共同因子的信息。

所以我不建议系统只学习“今天判断正确还是错误”。

---

## D4. 需要多少天才能检验一个假设？

下面提供一个方向预测的示例功效分析。

假设：

- 零假设准确率为 50%；
- 单侧检验；
- \(\alpha=0.05/3\)；
- 统计功效 80%；
- 每日预测相互独立；
- 不进行重复窥视。

采用正态近似：

\[
n\approx
\frac{
\left[z_{1-\alpha}\sqrt{p_0(1-p_0)}
+z_{0.8}\sqrt{p_1(1-p_1)}\right]^2
}{(p_1-p_0)^2}
\]

<card gap={3}>
  <title>不同预测能力所需独立交易日</title>
  {#each [{p:"52%",n:5510},{p:"55%",n:880},{p:"60%",n:217},{p:"65%",n:94},{p:"70%",n:52}] as a}
    <box gap={1}>
      <row>
        <text weight="medium">{a.p} 方向准确率</text>
        <spacer/>
        <text tabularNums={true}>{a.n.toLocaleString("en-US")} 日</text>
      </row>
      <box height={13} background="surface-tertiary" radius="sm" clip={true}>
        <box background="#64748b" width={`${a.n/5510*100}%`} height={13} radius="sm"/>
      </box>
      <caption>约 {(a.n/252).toFixed(2)} 个交易年</caption>
    </box>
  {/each}
  <caption>理论规划值，非精确二项检验结果；真实金融市场存在方向基准不对称、时间相关和选择偏差，实际要求可能更高。</caption>
</card>

如果市场历史上涨频率本身为 54%，那么 55% 的方向准确率并没有体现出相对市场基础概率的明显优势。

因此真正的确认性研究，应针对模型与基线的配对损失改善进行样本量规划。

令标准化效应量为：

\[
d=\frac{E[d_t]}{\sigma_{d_t}}
\]

在独立观测、相同单侧 α 和功效假设下：

\[
n\approx\frac{(2.128+0.842)^2}{d^2}
\]

| 标准化改善效应 | 近似所需有效交易日 | 时间 |
|---:|---:|---:|
| 0.10 | 882 | 3.5 年 |
| 0.15 | 392 | 1.6 年 |
| 0.20 | 221 | 10.5 个月 |
| 0.30 | 98 | 4.7 个月 |
| 0.50 | 36 | 1.7 个月 |

如果主要检验的是实际 Brier 损失改善，应该使用配对损失差的方差及长期方差来计算，而不是直接使用上表作为冻结样本量。

**两周可以证明系统能够运行，不能证明系统能够预测美股。**

对于低频宏观事件，确认机制的周期可能更长。即使拥有数千条板块与个股预测，独立 FOMC、CPI 或 EIA 事件次数仍然有限。

## D5. 每日学习与模型升级必须解耦

| 周期 | 允许执行 | 禁止执行 |
|---|---|---|
| 每日 | 评分、归因、发现缺陷、追加假设 | 因单日表现调整模型 |
| 每周 | 数据质量审计、归因汇总、按预定规则更新参数 | 挑选最近表现最好的模型直接替换 |
| 每月 | 候选模型开发、滚动探索性实验 | 使用已反复观察的样本冒充独立测试集 |
| 达到冻结样本量 | 确认性检验、版本升级审查 | 事后调整假设或主要指标 |
| 模型失效时 | 暂停、回滚、降级至基线 | 删除失败预测 |

这里需要区分两类模型变化：

1. **预注册算法的正常更新**，例如每周使用固定 252 日窗口重新估计 Beta。
2. **研究者修改算法**，例如增加新特征、改变概率校准方式、调整历史事件匹配门槛。

前者是既定模型流程的一部分，后者属于新模型版本，需要重新验证。

## D6. Champion–Challenger 模型

<box border radius="lg" padding={3} gap={2}>
  <grid columns={2}>
    <grid-item>
      <box border radius="md" padding={2} gap={1}>
        <caption>正式模型</caption>
        **Champion V1**
        <text size="sm">保持冻结，持续累计正式成绩。</text>
      </box>
    </grid-item>
    <grid-item>
      <box border radius="md" padding={2} gap={1}>
        <caption>影子运行</caption>
        **Challenger V2**
        <text size="sm">同时间、同资产、同目标生成预测。</text>
      </box>
    </grid-item>
  </grid>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  <box border radius="md" padding={2} align="center">
    **Paired Out-of-Sample Evaluation**

    <caption>每日配对损失差 · 冻结样本量 · α预算</caption>
  </box>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  <grid columns={2}>
    <grid-item>
      <box background="surface" border radius="md" padding={2}>
        <text color="success" weight="medium">通过升级门</text>
        <caption>生成新正式版本，保留全部旧成绩。</caption>
      </box>
    </grid-item>
    <grid-item>
      <box background="surface" border radius="md" padding={2}>
        <text color="secondary" weight="medium">未通过</text>
        <caption>保持影子运行、停止或记录证据不足。</caption>
      </box>
    </grid-item>
  </grid>
</box>

建议版本升级门：

| Gate | 条件 |
|---|---|
| G0 | 时间边界及数据质量通过 |
| G1 | 训练和预测结果可复算 |
| G2 | 完整保留失败与缺失记录 |
| G3 | 达到冻结有效样本量 |
| G4 | 相对主要基线改善达到实际效应门槛 |
| G5 | 预注册确认性检验通过 |
| G6 | 关键板块、时期和风险状态无未经解释的重大退化 |
| G7 | 独立评审通过、回滚方案可用 |

G6 的退化定义和容忍范围也需要预注册，避免看到结果之后任意否决或放行。

如果你坚持每天检查是否达到显著性，可以研究置信序列或正式的序贯检验方法；但普通固定样本 p 值不能在每天重复查看后仍按原 α 解释。

---

## D7. 金融预测中的八种典型失败模式

| 失败模式 | 表现 | 对策 |
|---|---|---|
| Regime Confusion | 把不同货币政策与波动环境下的事件视为同类 | 事前可计算的 regime 门 |
| Look-ahead Bias | 使用08:30数据生成07:30预测 | Point-in-time 快照 |
| Survivorship Bias | 用今天的MAG7、指数成分回看历史 | 动态历史资产池 |
| Selection Bias | 只统计成功匹配或成功预测的样本 | 完整 forecast slot |
| Narrative Overfitting | 每次涨跌都有事后合理解释 | 事前机制声明与未来验证 |
| Cross-sectional Pseudoreplication | 把20个相关资产当20个独立实验 | 交易日级统计、联合依赖建模 |
| Confidence Inflation | 小样本历史事件被转换为高置信概率 | 收缩估计、概率校准 |
| Adaptive Overfitting | 根据连续几天结果不断改模型 | Champion–Challenger、冻结测试 |

对于 regime 模块，V0.1 不需要立即上复杂的 HMM。

建议先用滞后波动率、趋势、利率变化和已知宏观日程定义少量可观测状态；如采用隐状态模型，必须使用预测时点的 filtered probability，而不是使用未来观测得到的 smoothed probability。

---

# E. 风险与合规

## E1. 研究记录与投资建议的边界

SEC 对投资顾问的定义不仅包括明确的证券买卖建议，也可能包括以获得报酬为目的、经常向他人提供证券分析或报告的业务。

因此，不是只要避免“买入”两个字，或者添加免责声明，就一定不属于受监管活动。<Cite refs={["turn542775search0","turn542775search4"]}/>

| 表述 | 建议 |
|---|---|
| 模型预测上涨概率为58%，尚未完成样本外验证 | 适合研究记录 |
| 预测与历史基线相比未证明存在增值 | 适合研究记录 |
| 历史事件样本仅有3次，无法支持稳定预测关系 | 适合研究记录 |
| 今日应该增持某股票 | 涉及投资建议 |
| 针对你的资产情况，应降低某板块仓位 | 涉及个性化投资建议 |
| 模型已经保证获利或具备稳定超额收益 | 不应使用未经充分验证的保证性表述 |

私人研究、自用工具、公开媒体分析、收费研究服务和个性化投资咨询的监管边界并不相同。未来如果商业化，应由熟悉实际业务所在地法律的合规人员审查。

建议统一研究记录声明：

> 本系统用于金融预测方法、历史数据及模型性能的研究。所有预测均为具有不确定性的统计估计，不构成证券买卖建议、个性化投资推荐或收益保证。历史表现不代表未来结果。

## E2. 数据授权

| 来源 | 核心风险 | 建议 |
|---|---|---|
| Yahoo Finance | 自动访问、持久存储、第三方行情版权和再分发限制 | 核查授权，不能默认可大规模采集或公开分发 |
| EIA | 大部分政府资料可复用，但存在第三方受保护内容与 API 条款 | 保存来源、遵守调用和复用政策 |
| Fed / FRED / ALFRED | 部分系列来自第三方，授权及发布时间需分别核实 | 按数据系列维护权利信息 |
| BLS | 数据发布时间、修订记录及来源规范 | 保存初始公布版本 |
| GICS / 指数成分 | 分类体系、指数数据与成分权重可能有授权要求 | 不默认允许公开再分发 |

Yahoo 官方服务条款对自动化访问和构建某些聚合数据服务有限制，其 API 条款也包含数据使用方面的要求。EIA 官方政策则明确允许广泛使用和分发其资料，但第三方受保护内容仍有例外。<Cite refs={["turn598180search11","turn598180search15","turn542775search13","turn542775search21"]}/>

官方条款：

[Yahoo Terms of Service](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html) · [EIA API Terms](https://www.eia.gov/opendata/terms-of-service.php) · [EIA Copyright and Reuse](https://www.eia.gov/about/copyrights_reuse.php)

建议每个数据源增加：

```text
license_id
terms_url
terms_checked_at
automated_access_allowed
retention_allowed
redistribution_allowed
commercial_use_allowed
rights_review_status
```

如果授权尚未确定，设置 `rights_review_status=UNVERIFIED`，禁止将原始数据或受限制的派生数据公开打包。

---

# F. 最小可执行的两周落地计划

## F1. 推荐独立 GitHub 项目

项目名建议：

**`daily-market-forecast-lab`**

将原有历史冲击引擎作为只读证据提供模块接入，不修改其历史判词及冻结协议。

```text
daily-market-forecast-lab/
├── README.md
├── pyproject.toml
├── configs/
│   ├── universe.yaml
│   ├── sources.yaml
│   ├── targets.yaml
│   └── schedule.yaml
├── protocols/
│   ├── preregistration.yaml
│   ├── evaluation.yaml
│   ├── attribution.yaml
│   └── promotion_gate.yaml
├── src/
│   ├── market_calendar.py
│   ├── pit_snapshot.py
│   ├── source_registry.py
│   ├── episode_adapter.py
│   ├── event_resolver.py
│   ├── regime_engine.py
│   ├── feature_builder.py
│   ├── baseline_engine.py
│   ├── factor_model.py
│   ├── forecast_engine.py
│   ├── prediction_ledger.py
│   ├── outcome_resolver.py
│   ├── scoring_engine.py
│   ├── attribution_engine.py
│   ├── counterfactual_replay.py
│   ├── hypothesis_registry.py
│   ├── experiment_tracker.py
│   ├── promotion_gate.py
│   └── graph_export.py
├── schemas/
│   ├── ledger.sql
│   ├── prediction.schema.json
│   ├── outcome.schema.json
│   └── attribution.schema.json
├── tests/
│   ├── test_asof_boundary.py
│   ├── test_calendar.py
│   ├── test_immutable_ledger.py
│   ├── test_missing_prediction.py
│   ├── test_horizon_elapsed.py
│   ├── test_scoring.py
│   ├── test_factor_attribution.py
│   ├── test_no_hindsight_replay.py
│   └── test_promotion_gate.py
├── data/                  # 不提交受限制数据
├── artifacts/
├── reports/
└── scripts/
    ├── run_premarket.py
    ├── run_postmarket.py
    ├── run_reconciliation.py
    └── run_weekly_review.py
```

## F2. 两周实施顺序

<box border radius="lg" padding={3} gap={3}>
  <title>10 个工作日工程路线</title>
  <svg viewBox="0 0 350 246" width="100%">
    {#each Array.from({length:10},(_,i)=>i+1) as d}
      <text x={143+(d-1)*20} y="15" fontSize="10" fill="currentColor" textAnchor="middle">{d}</text>
      <line x1={133+(d-1)*20} x2={133+(d-1)*20} y1="22" y2="229" stroke="currentColor" opacity=".07"/>
    {/each}
    {#each [{n:"合同与Schema",s:1,e:2},{n:"PIT与交易日历",s:2,e:3},{n:"基线及因子模型",s:3,e:4},{n:"冻结预测账本",s:4,e:5},{n:"评分及归因",s:5,e:7},{n:"知识图谱与假设库",s:6,e:8},{n:"对抗测试与复算",s:7,e:9},{n:"运行验收",s:9,e:10}] as a,i}
      <text x="4" y={37+i*26} fontSize="10.5" fill="currentColor">{a.n}</text>
      <rect x={133+(a.s-1)*20+1} y={25+i*26} width={(a.e-a.s+1)*20-3} height="16" rx="3" fill={i===7?"#16a34a":i===6?"#d97706":"#64748b"} opacity=".8"/>
    {/each}
    <line x1="233" y1="20" x2="233" y2="231" stroke="currentColor" strokeDasharray="3 3" opacity=".35"/>
    <text x="183" y="242" fontSize="10" fill="currentColor" textAnchor="middle">第一周</text>
    <text x="283" y="242" fontSize="10" fill="currentColor" textAnchor="middle">第二周</text>
  </svg>
</box>

| Day | 实施重点 | 当日验收 |
|---|---|---|
| 1 | 冻结预测目标、资产池、研究合同 | 合同可哈希 |
| 2 | SQLite Schema、事件接口 | 关键实体及版本关系成立 |
| 3 | PIT 数据快照、交易日历 | 未来数据注入测试失败关闭 |
| 4 | B0–B6 基线与因子模型 | 同输入可复算 |
| 5 | 预测账本、盘前任务 | 迟到预测无法伪装成正常记录 |
| 6 | 收盘数据验证、评分引擎 | Brier/Log Loss 等黄金样例通过 |
| 7 | 误差归因与反事实重放 | 原始预测不可覆盖 |
| 8 | 知识图谱及假设登记 | 观察不能直接升级为规则 |
| 9 | 对抗测试、故障注入 | 门禁实际拦截违规输入 |
| 10 | 冻结 V0.1 工程版本 | 完整运行链可审计 |

从第一天就可以开始记录合法数据快照和最简单的基线预测，不必等所有模块完工。

但第一天到第十天如果发生协议、模型或评价口径变化，这些数据必须归入各自版本，不能事后冒充一个统一的冻结确认性样本。

## F3. 每日调度

| 美东时间 | Job | 动作 |
|---|---|---|
| 06:45 | `calendar_check` | 检查是否交易日及实际收盘时间 |
| 07:00 | `create_forecast_slots` | 冻结应预测资产池 |
| 07:05 | `collect_inputs` | 收集授权行情、新闻与官方数据 |
| 07:25 | `seal_input_snapshot` | 冻结输入信息集 |
| 07:25–07:29 | `run_forecast_models` | 正式模型、基线、影子模型预测 |
| 07:30 | `seal_prediction_batch` | 冻结预测账本并提交时间戳 |
| 收盘+15分钟 | `resolve_outcomes` | 取得实际行情 |
| 收盘+30分钟 | `verify_and_score` | 数据校验及评分 |
| 收盘+45分钟 | `run_attribution` | 误差分类及因子分解 |
| 收盘+60分钟 | `register_hypotheses` | 追加候选经验 |
| 下一交易日前 | `reconcile_revisions` | 检查行情修订 |
| 每周 | `weekly_review` | 汇总诊断，不自动升级模型 |

使用支持时区的调度器，或每五分钟启动一次轻量任务调度入口，由程序结合交易日历计算应执行的 job。

对于提前收盘、节假日、任务重试和进程故障，不能只依赖普通固定时间 cron。

## F4. 推荐开源项目

| 项目 | 链接 | 适用组件 |
|---|---|---|
| exchange_calendars | [gerrymanoim/exchange_calendars](https://github.com/gerrymanoim/exchange_calendars) | 交易日历及交易时间 |
| MLflow | [mlflow/mlflow](https://github.com/mlflow/mlflow) | 实验及模型追踪 |
| StatsForecast | [Nixtla/statsforecast](https://github.com/Nixtla/statsforecast) | 统计预测基线与滚动评估 |
| HierarchicalForecast | [Nixtla/hierarchicalforecast](https://github.com/Nixtla/hierarchicalforecast) | 层级预测协调 |
| scikit-learn | [scikit-learn/scikit-learn](https://github.com/scikit-learn/scikit-learn) | Logistic Regression、概率评分与校准 |
| statsmodels | [statsmodels/statsmodels](https://github.com/statsmodels/statsmodels) | 回归、因子模型及统计诊断 |
| NetworkX | [networkx/networkx](https://github.com/networkx/networkx) | 轻量知识图谱 |
| ALFRED | [官方 API 文档](https://fred.stlouisfed.org/docs/api/fred/alfred.html) | 宏观历史版本查询 |
| M4 Benchmark | [M4 Competition](https://github.com/Mcompetitions/M4-methods) | Benchmark 组织方式参考 |

其中交易日历、MLflow 和 ALFRED 的相关功能已通过官方文档核查。MLflow 适合保存运行参数、指标、模型与实验记录，但不能替代独立、不可变的预测账本。<Cite refs={["turn759361search5","turn759361search2","turn153252search9"]}/>

其他项目是建议纳入技术选型的开源组件，本次未逐个安装运行或验证具体版本兼容性。

---

## F5. 最容易自欺的三个点

<box gap={3}>
  <row align="start">
    <box background="surface-secondary" radius="lg" size="40px" align="center" justify="center">
      <icon name="clock-alert" size="xl"/>
    </box>
    <box flex={1} gap={1}>
      **第一：将事后信息伪装成盘前知识。**

      最大风险不是程序把未来日期的数据读进来，而是同一天的08:30宏观数据、新闻修订、共识变化被悄悄纳入07:30预测。

      <text weight="medium" color="secondary" size="sm">防线：逐版本数据可用时间 + 不可变预测账本 + 独立时间证明。</text>
    </box>
  </row>
  <divider/>
  <row align="start">
    <box background="surface-secondary" radius="lg" size="40px" align="center" justify="center">
      <icon name="chart-no-axes-combined" size="xl"/>
    </box>
    <box flex={1} gap={1}>
      **第二：将大量资产记录伪装成大量独立证据。**

      一次市场共同冲击可能导致SPX、NDX、11个板块和MAG7同时预测正确。不能据此宣称获得了20次独立验证。

      <text weight="medium" color="secondary" size="sm">防线：按交易日和事件聚合、配对损失、因子残差、依赖性修正。</text>
    </box>
  </row>
  <divider/>
  <row align="start">
    <box background="surface-secondary" radius="lg" size="40px" align="center" justify="center">
      <icon name="brain" size="xl"/>
    </box>
    <box flex={1} gap={1}>
      **第三：将事后解释能力伪装成学习能力。**

      LLM 每天都能找出一个看似合理的市场解释。解释越来越丰富，并不意味着未来预测越来越准确。

      <text weight="medium" color="secondary" size="sm">防线：假设成熟度管理 + 冻结独立测试 + Champion–Challenger 升级门。</text>
    </box>
  </row>
</box>

---

# G. 最终研究裁决

虽然你要求的是 A—F，但有必要给整个方案增加一个最终裁决，以明确研发目标。

| 能力 | 当前方案裁决 |
|---|---|
| 每日可验证预测体系 | GO |
| 知识图谱与预测账本 | GO |
| 历史冲击引擎接入预测特征 | GO，限候选研究 |
| 概率预测及多资产因子体系 | GO |
| 每日自动评分和诊断 | GO |
| 单次误差自动确定真实原因 | NOT_ESTABLISHED |
| 每日根据结果自动修改正式模型 | HOLD |
| 两周证明市场预测能力 | NOT_ESTABLISHED |
| 长期独立样本验证 | REQUIRED |
| 直接扩展成自动交易系统 | OUT_OF_SCOPE |

本次研究完成了方法与工程架构设计，核查了主要文献、监管指引和部分开源项目，但没有接入真实行情执行回测，也没有对具体预测模型做样本外验证。因此，所有工程阈值、模型选择和两周计划均属于待冻结的设计建议，而不是实证研究结论。

**我认为这个项目真正值得研究的核心命题是：**

> 在严格的时间信息边界和不可变证据体系下，宏观事件知识、历史类比和市场结构信息，能否持续为简单金融预测基线提供可复算、可证伪、具有样本外稳定性的增量预测能力？

如果最终发现历史类比不能改善每日涨跌预测，却能够显著改善波动率预测、尾部风险估计或特定市场状态下的概率校准，这同样是有价值的研究成果。

系统成功的标准不是每天都能解释市场，而是能够经过长期积累，可靠地分辨：**自己究竟知道什么、不知道什么，以及哪些知识真正改善了未来预测。**