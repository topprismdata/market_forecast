# 第一次运行的记录（2026-12-13）

> **更正（评审指出，成立）**：下面那批 07:20 的记录**不是合法的前瞻性账本条目**。
> `issue_day=2026-12-11` 意味着发布日已过去，但它的 `target_date`（12-14 起）落在未来——
> 这是"用过去发布日预测未来"，只有 alpha=0 时才不涉及前视（方向恒 0.5）。
> 正确的前瞻发布日是 **2026-12-14 07:20 ET**（今天 12-13 尚未到达），此时输入应为 12-11 收盘。
> 该日预测已在 `--demo` 模式下打印，**未写入账本**；`run_daily.py` 现在拒绝为未来发布日写账本。

## 数据

| 项 | 值 |
|---|---|
| 来源 | Yahoo chart API `v8/finance/chart/SPY?range=2y&interval=1d` |
| bar 数 | 501（2024-12-12 → 2026-12-11） |
| snapshot hash | `ea8c91e0c7c0696f`（内容哈希） |
| 最后收盘 | 2026-12-11，705.29 |
| r_{T-1} | +0.254% |
| σ̂_60（ddof=1） | 0.01330（1.33%/日） |

## 产出的四条预测（DAILY-2026-12-11-0720-ET）

| horizon | target_date | p_up | q10 … q90 |
|---|---|---:|---|
| H_CLOSE_1 | 2026-12-14 | 0.5000 | −1.70% … +1.70% |
| H_CLOSE_5 | 2026-12-18 | 0.5000 | 同上 |
| H_CLOSE_10 | 2026-12-28 | 0.5000 | 同上 |
| H_CLOSE_21 | 2027-01-13 | 0.5000 | 同上 |

链头推进到 seq=4，`settle_and_score` 报 `pending=4`（四条都未到期，正确）。

## 为什么全是 0.5000 —— 这是设计结果，不是 bug

v0 的 alpha=0：

$$p_{\text{up}}=\Phi\!\left(\frac{0 \cdot r_{T-1}}{\hat\sigma}\right)=\Phi(0)=0.5$$

对**三个** horizon 都一样。含义：模型没有任何方向信念，只说"收益围绕 0 对称分布，宽度 σ̂_60"。

三条后果必须写下来：

1. **Brier 恒为 0.25**，与掷硬币等价。它就是后面一切模型的**及格线**：任何模型赢不了 0.25，就是没学到东西。
2. **区间宽度对每个 horizon 相同**。严格说 5 日收益的 σ 应是 $\sigma\sqrt{5}$，v0 没有做期限缩放——这是刻意的：先跑通链路，不引入未验证的缩放假设。下一步若要改，是**新模型 id**，不是改 v0。
3. **target_date 由 NYSE 假日表推导**，不是"已落库序列第 h 条"。第一版我用了后者，会把数据缺口藏进 target_date，已改掉。

## 运行中发现并修掉的两个问题

| 问题 | 现象 | 修法 |
|---|---|---|
| 发布时刻写成 07:25 整 | 四条全被 `DAILY_PRE must be issued before 07:25` 拒绝 | 改为 07:20（截点是开区间 `<07:25`） |
| 到期日取"库内第 h 条" | 缺一天就会把缺口当靶目 | 改用 `nyse_sessions()` 推导真实交易日 |

第二条正是账本一开始要防的那类偷换，在我自己的第一个运行脚本里又出现了一次。

## 更正后重跑的 DEMO（2026-12-14 07:20 ET，不写账本）

| horizon | target_date | p_up | q10 … q90 |
|---|---|---:|---|
| H_CLOSE_1 | 2026-12-15 | 0.5000 | −1.70% … +1.70% |
| H_CLOSE_5 | 2026-12-21 | 0.5000 | 同上 |
| H_CLOSE_10 | 2026-12-29 | 0.5000 | 同上 |
| H_CLOSE_21 | 2027-01-14 | 0.5000 | 同上 |

`forecast_ledger` 行数 = 0，链头 = GENESIS —— 演示没有污染账本。

## 未决

- `calendar_coverage=SPY:NONE` —— `session_calendar` 未导入官方日历，结算缺口检测目前不保证（计划 §4.1 已声明该限制）。
- 期限缩放（σ→σ√h）未做，见后果 2。
- 下一步的最小真实验证：等 2026-12-14 收盘后跑 `settle_and_score`，看 H_CLOSE_1 的 realized_return 与实际收盘是否一致。

## 生产库与前置检查（2026-12-13 补）

| 库 | 状态 | 用途 |
|---|---|---|
| `/tmp/mkt.db` | 4 行污染（issue=2026-12-11 = 数据截止日），链头 seq=4 | **废置**，append-only 删不掉；`preflight` 判 FAIL |
| `data/ledger.db` | 0 行，链头 GENESIS，SPY 501 bar 至 2026-12-11 | **生产库**，已入 git 忽略之外的 `data/` |

`tools/preflight.py` 三检：链头/行数一致、bar 数 ≥61、**无 `issue_day <= 数据截止日` 的违规行**。
实测干净库 exit 0、污染库 exit 1 并列出违规行。定时任务必须先跑它。

副发现：`/tmp/mkt.db` 的最后一根 SPY 收盘是 705.28，`data/ledger.db` 重新拉取后是 705.29 ——
Yahoo 对同一交易日的收盘值有微小修订。`source_snapshot_hash` 会因此不同（`ea8c91e0…` vs `2f32f738…`），
这正是快照哈希存在的理由；也说明**生产库应在发布当天重新 seed**，而不是复用几天前的库。

## 定时任务（2026-12-13 装好，未启用真实运行前已验证门禁）

`tools/schedule_install.sh` 写 `~/Library/LaunchAgents/com.marketforecast.daily.plist`，
工作日 07:30 本地时间执行：

```
python3 tools/preflight.py data/ledger.db SPY && python3 tools/run_daily.py data/ledger.db SPY
```

`&&` 保证 preflight 不过就在写账本前中止。stdout/stderr 进 `data/daily.log`。

**未执行安装**：plist 的 `StartCalendarInterval` 按本地时区解释，机器不在 ET 就会错点；
且 12-14 首次生产需先重 seed（见 `docs/plans/2026-12-14-production-run.md` 步骤 1–3），
定时任务本身不做 seed。真实启用前需二选一：把机器时区确认/改写为 ET 触发时刻，或在脚本内做 ET 判断。
