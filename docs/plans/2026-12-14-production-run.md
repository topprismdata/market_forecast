# 2026-12-14 首次生产发布（操作清单）

## 时刻
发布 07:20 ET（`DAILY_PRE` 截点 07:25 为开区间）；launchd 07:30 触发，晚于截点不会被拒。
门禁实测：07:19 ET → REJECT，07:20 ET → ALLOW。

## 当天顺序（必须按此顺序）

1. **重 seed**（Yahoo 会对同一交易日收盘微调，生产库不留几天前的快照）：
   `python3 tools/seed_spy.py data/ledger.db SPY 2y`
   **必须在开盘前跑完（07:20 前）**：Yahoo 在盘中会返回 12-14 的**部分 bar**（非空 OHLC），
   `seed_spy` 会把它按 `16:05 ET` 可得的收盘写进库。那样这根 bar 记的是盘中价、却声称
   收盘后才可得——`predict` 读不到它（严格 `< issue_day`），但**结算**会读到，
   当天 h=1 的 realized 就是伪值。收盘后那次 seed 才是当日的真实收盘。
2. **前置检查**：`python3 tools/preflight.py data/ledger.db SPY`
   —— 未过则**停止**，不写任何东西。未过通常意味着账本被污染或数据不足。
3. **发布**：`python3 tools/run_daily.py data/ledger.db SPY`
   —— 写 4 条 `DAILY_PRE`，链头 GENESIS→seq 4。
4. **当日收盘后（16:05 之后）**：再次 seed 补入 12-14 的 bar，然后
   `python3 -c "…settle_and_score…"`。
   预期：`calendar_coverage=SPY:OFFICIAL`（2024–2028 官方日历已导入），
   `H_CLOSE_1` 结算成 1 条（`C_{12-14}/C_{12-11}-1`），其余 3 条 pending。
   （沙盒复盘：用过去的 issue day 2026-12-04 走**完整时间线**——先删掉该日及之后的 bar
   使目标未实现 → 走真实 `insert_forecast`（含链、07:20 门禁、三层反前视）→ 还原 bar →
   `settle_and_score`。结果 settled=2（H_CLOSE_1 目标 12-04、H_CLOSE_5 目标 12-10），
   pending=2；两条 `realized` 与手算 `C(tgt)/C(12-03)-1` 均到 1e-8 一致，`observed_at`
   为墙钟 2026-12-13（晚于两根 bar 的 16:05 可得时刻）。
   另验：把目标 bar 的 `available_at` 推到未来 → 结算被拒且不写任何 outcome 行。）
5. **记账**：把 run 的 stdout 追加到 `data/daily.log`（launchd 已重定向）。

## 验收判据（可机械核对）

| 检查 | 期望 |
|---|---|
| preflight 在步骤 1 之后 | exit 0，`last=2026-12-11` |
| 步骤 3 之后 `forecast_ledger` 行数 | 4 |
| 四条 `issued_at` | `2026-12-14T07:20:00-05:00` |
| 四条 `target_date` | **12-14 / 12-18 / 12-28 / 2027-01-13**（ADR 0001 方案 D：`C_{T+h-1}`，实测 `build()` 输出） |
| `p_up` | 四条都是 0.5000（α=0，方向无信息） |
| 步骤 4 之后状态 | settled=1（H_CLOSE_1），pending=3，`calendar_coverage=SPY:OFFICIAL` |

## 已知限制（不得在公开叙述中抹掉）

- 日历已解决（2026-12-13）：`session_calendar` 导入 2024–2028 官方交易日 1255 行，
  `calendar_coverage(SPY)=OFFICIAL`。2025-01-09 为全国哀悼日休市（滚动假日表未列）。
  改动日历后必须重跑 `python3 tools/import_calendar.py data/ledger.db SPY`
  （它做双向等号校验：完整年份的日历会话集 == 已落库 bar 集）。
- 方案 D 下 `H_CLOSE_1` 的结算终点是**当日收盘 12-14**（`C_T/C_{T-1}`）。
- 期限缩放（σ→σ√h）未做：四个 horizon 区间宽度相同，这是 v0 刻意的最小假设。
- 预测为常数 0.5：本次发布的价值在于**证明链路可运行**，不含任何市场观点。
