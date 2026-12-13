# 计划：多层多 horizon 预测账本（v0.1）

> 状态：**待用户批准**。批准前不建代码目录、不写实现。
> 上游裁决见 `README.md` 与 `docs/research/`。本文件是唯一实现依据，任何偏离须先改本文件。

## 0. 坐标系（一切由此推导）

交易日 `T`：预测日。`C_t`：第 `t` 日收盘价。

$$Y_{T,h}=\frac{C_{T+h-1}}{C_{T-1}}-1$$

- `T-1` 为上一交易日收盘（信息截止之后不可成交）。`H_CLOSE_1` 与既有口径一致。
- 预测在 `T` 日 **07:25 America/New_York** 冻结。
- 收益含隔夜跳空：$1+r=(1+r_{\text{overnight}})(1+r_{\text{RTH}})$。故 07:25 是该收益的**信息截止点，不是收益起点**。

## 1. horizon 表与统计可行性（先算能不能检验，再谈模型）

单侧 α=0.05、目标 p_up=0.55 时，近似所需独立点数 $N\approx\left(\frac{1.645}{0.55-0.5}\right)^2\cdot 0.25\approx 271$（正态近似，实际偏差见 §5）。

| horizon | h(交易日) | 标签 | 非重叠步长 | 达到 271 独立点所需日历 | 裁决 |
|---|---:|---|---:|---|---|
| H_CLOSE_1 | 1 | 单日 | 1 | ≈1.1 年 | 主检验层 |
| H_CLOSE_5 | 5 | 周 | 5 | ≈5.3 年 | 可检验（慢） |
| H_CLOSE_10 | 10 | 双周 | 10 | ≈10.6 年 | 仅描述性（用户要的双周档；独立点不足，不做显著性） |
| H_CLOSE_21 | 21 | 月 | 21 | ≈22 年 | 仅描述性，不做显著性检验 |
| H_CLOSE_63 | 63 | 季 | 63 | ≈66 年 | **不检验**，只登记 |
| H_CLOSE_252 | 252 | 年 | 252 | ≈270 年 | **不检验**，标 `UNTESTABLE` |

规则：
- **标签不得混频。** 63 日收益不能当 1 日标签用；日频样本不因历史久远被抽稀（REJECT 的「分级采样」即违反此条）。
- 重叠标签允许（每天预测未来 21 日），但显著性检验用**非重叠子样本**或 block bootstrap，报告两个数：样本数 N、时间跨度。
- 年度层冻结进入账本，但永久标 `UNTESTABLE`，任何"年度预测准确"的结论视为自欺。

## 2. 三层分层

| 层 | 资产 | 说明 |
|---|---|---|
| 宏观 | SPY（大盘代理） | 1 条/日/horizon |
| 中观 | 11 个 GICS 板块 ETF | 与 SPY 强相关，独立样本远少于 13，评估时按相关性折减 |
| 微观 | 个股（MAG7 起） | 事件驱动弱、噪声高，最后接入 |

每层有独立基线：M1 昨日收益动量、M2 均值回复、M3 板块 β 回归到 SPY。

准入判据（预注册，二选一都不许事后改）：**在非重叠子样本上，预先指名的 1 条主基线被击败（Brier 更低且配对检验 p<0.05）** 即准入；另两条只作报告。不得用「击败哪条基线」的选择自由换取准入——主基线在注册表里写死，替换一次算一次新的 experiment。未准入 → 该条 `NO_SKILL`。

## 3. 三类记录，三个评价合同（GPT 第 4 轮）

| 类型 | 定义 | 评价什么 |
|---|---|---|
| `ROLLING_FORECAST` | 每个交易日对新目标发一版 | 持续预测能力（Brier / Pinball / 校准） |
| `FIXED_TARGET_REVISION` | 同一 target 到期前被修订 | 学习效率：修正增益 = Brier(旧) − Brier(新)；修正序列相关性 ≈ 0 |
| `EVENT_POST` | 宏观发布后（CPI/NFP 08:30 ET 等）重发 | 独立预测族，**绝不与发布前合并评分**；只在共同事件日配对比较 |

**最易自欺处**：把滚动新目标当成对旧预测的修正。`ROLLING_FORECAST` 与 `FIXED_TARGET_REVISION` 必须在账本上字段级隔离（不同 target_key）。

## 4. 账本 schema（SQLite，追加式，单链头）

```sql
daily_observation(asset_id, session_date, o,h,l,c, source_snapshot_hash, available_at)
forecast_ledger(forecast_id PK, asset_id, layer, horizon_id, target_key, batch_id,
                forecast_family /* DAILY_PRE | EVENT_POST */,
                revision_of NULL, revision_reason NULL,
                issued_at, p_up, q10,q25,q50,q75,q90,
                model_hash, protocol_hash, input_hash, forecast_hash,
                prev_hash /* 链 */)
outcome_ledger(asset_id, target_key, realized_return, observed_at, outcome_hash)
evaluation_ledger(forecast_id, outcome_id, brier, pinball_sum, hit_dir, eval_version, evaluated_at)
```

不可变约束（每条要有负例测试）：
- `forecast_id` 与 `(asset_id,target_key,model_hash,horizon_id)` 唯一；重复插入报错而非覆盖。
- `DAILY_PRE`：`issued_at`（ET 本地时刻）必须 **< 07:25**。
- `EVENT_POST`：`released_at ≤ issued_at ≤ released_at + 5min`。v0 的事件表**只登记 08:30 ET 发布的事件**（CPI / NFP / PCE），因此实际窗口是**闭区间 [08:30, 08:35]**，08:35:00 整合法。FOMC（14:00 ET）、ISM（10:00 ET）**不在 v0 范围**，遇到即拒绝；扩事件表须新增版本，不得悄悄放宽窗口。两族各自独立的发布窗口，不是同一个 07:25 一刀切（否则 §8 的事件族永远写不进库）。
- 两族都要求 `issued_at < outcome.observed_at`；且 `target_date` 必须晚于 `issued_at` 日或之前最近一个已落库交易日（禁止把已发生区间当预测）。
  - **ADR 0001 方案 D（2026-12-13 用户裁决）**：目标 `target_date = C_{T+h-1}`，h=1 时就是 T 当日收盘。这与上一条不矛盾——约束的是“输入已收盘的 bar”，而 T 日 07:20 发布时 T 的收盘尚未发生（数据可得时刻 16:05 ET）。实现落点：`run_daily.build()` 取 `target = sessions[h-1]`，`ledger.record_outcome()` 取 `base = C_{T-1}`（target 前第 h 个交易日）、跨度恰好 h 日。
- `prev_hash` 必须指向该链当前头；插入即推进头。
- 修订只能新增行（`revision_of` 指向旧行），不能 UPDATE 已发布行。

### 4.1 交易日历来源（结算缺口检测的前提）

| 等级 | 来源 | 缺口检测 |
|---|---|---|
| `OFFICIAL` | `session_calendar` 入库的交易所日历 | 可信：应有会话缺失 → `VOID(DATA_GAP)` |
| `DERIVED` | 程序推导的 NYSE 假日日历（工作日 − 已知假日，含周六提前/周日推后） | **有条件可信**，报告必须标 `derived=true`；推导错一天会误判 |
| `NONE` | 只能看已落库序列 | **不可信**：从未入库的会话结构上不可见，缺口变成 pending，报告必须标 `calendar_coverage=NONE` |

禁止把 `DERIVED` 当作 `OFFICIAL` 上报。`settle_and_score` 必须返回每个资产的等级。

**日历来源现状（2026-12-13 更新）**：`src/ledger/calendar.py` 的假日表覆盖 **2024–2028**，逐条抄自 `docs/research/nyse/README.md`（2026–2028 为当日直取；2024/2025 为两份 Wayback 官方快照）。2025-01-09 全国哀悼日休市由 ICE 2024-12-30 新闻稿单独取证补入。`tools/import_calendar.py` 把表展开为 1255 个交易日写入 `session_calendar`，使 `calendar_coverage=OFFICIAL`；导入前做双向校验（完整年份的日历会话集必须与已落库 bar 集完全相等）。表外年份（2023 及更早）仍抛 `calendar out of range`，禁止规则外推。

## 5. v0 模型（对照物，不是"模型"）

```
p_up = Φ( α·r_{T-1} / σ̂_60 )
μ,σ = clip(α·r_{T-1}, ±1%), 60 日滚动标准差 (ddof=1)
q = 正态分位数(μ,σ)
α = 预注册常数（候选 {−0.1, 0, +0.1}，训练期外选择，不事后调）
```

已知能力上限：α 符号决定方向，σ 只决定置信宽度 → **改变 σ 不改变方向判定**。这使 v0 成为诚实对照：如果 v0 都比它好不了，说明能力来自噪声。

## 6. 归因分类树（收盘后）

先核前提，再谈模型错：

1. `DATA_GAP`：缺失交易日、复权/拆股回填 → 目标无效，标 `VOID`，不进评分。
2. `IDENTITY`：资产错配、ETF 分红除息、非交易日 → `VOID`。
3. `COMPARABILITY`：8 点 σ 变化导致区间不可比 vs α 变化 → 归因到具体参数。
4. `MODEL_BIAS`：仅当 1–3 均排除时归因，且需 ≥N 天累积才能下结论。
5. `NOISE`：默认分类。任何单日结论一律 `NOISE`。

## 7. α 预算（15 个假设怎么办）

三层 × 5 horizon = 15 条链。按 horizon 分组做**分级序贯检验**：

| 组 | 检验方式 | 预算 |
|---|---|---|
| horizon=1（3 条：宏/中/微） | 组内 Holm，组 α=0.05 | 最先检验 |
| horizon=5（3 条） | 组内 Holm，组 α=0.05 | h=1 结案后 |
| horizon=10 / 21（各 3 条） | 只报描述统计，不做显著性 | — |
| 合计 | 三层 × 6 档 = 18 条链；仅 h=1、5 两档（6 条）进入显著性检验 | — |
| horizon=63/252（6 条） | `UNTESTABLE`，永久登记 | — |

**纪律**：h=1 组未结案前，禁止看 h=5 组结果后回头改 h=1 模型。

## 8. 执行时序

```
07:25 ET   冻结 input_hash → 生成 DAILY_PRE 全部 horizon → 写 forecast_ledger
16:05 ET   采集收盘 → outcome_ledger（target_key 到期才写）
T+1 07:10  评估前日到期目标 → evaluation_ledger + 归因分类
事件日 released_at+≤5min 生成 EVENT_POST（v0 只含 08:30 事件 → 08:30–08:35）
```

## 9. 验收（开工后第一批测试）

| # | 测试 | 通过条件 |
|---|---|---|
| T1 | 插入同 target 两次 DAILY_PRE | 第二次抛唯一约束 |
| T2 | 篡改已发布 p_up | UPDATE 被触发器拒绝 |
| T3 | 07:26 发布 | 拒绝 |
| T4 | revision 指向不同 target_key | 拒绝（防止把滚动预测当修正） |
| T5 | 把 EVENT_POST 混入 DAILY_PRE 评分 | 查询层拒绝/过滤并计数 |
| T6 | 缺一天收盘 | 目标 `VOID`，跨日收益不得当单日 |
| T7 | 非重叠子样本 vs 全样本 N | 两者都写入报告，缺一不可 |

## 10. 不做（明确排除）

- 不做分级采样密度（REJECT）。
- 不报经济收益、仓位、夏普 —— 那是量化层，另立仓库（GPT：`Daily Decision & Risk Engine`，报价用发布后首个可成交价如开盘价，且明确成本假设）。
- 不用 Yahoo 全历史复权数据冒充"当时可得"（Croushore & Stark 实时数据原则）：历史回测与真实前瞻分别标注，前瞻记录是唯一可信证据。
- 季节/年度层不做显著性检验。
