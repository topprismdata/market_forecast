# 2026-12-14 首次生产发布（操作清单）

## 时刻
发布 07:20 ET（`DAILY_PRE` 截点 07:25 为开区间）；launchd 07:30 触发，晚于截点不会被拒。
门禁实测：07:19 ET → REJECT，07:20 ET → ALLOW。

## 当天顺序（必须按此顺序）

1. **重 seed**（Yahoo 会对同一交易日收盘微调，生产库不留几天前的快照）：
   `python3 tools/seed_spy.py data/ledger.db SPY 2y`
2. **前置检查**：`python3 tools/preflight.py data/ledger.db SPY`
   —— 未过则**停止**，不写任何东西。未过通常意味着账本被污染或数据不足。
3. **发布**：`python3 tools/run_daily.py data/ledger.db SPY`
   —— 写 4 条 `DAILY_PRE`，链头 GENESIS→seq 4。
4. **当日收盘后（16:05 之后）**：再次 seed 补入 12-14 的 bar，然后
   `python3 -c "…settle_and_score…"` 应把 `H_CLOSE_1` 从 pending 转为 settled，其余 3 条仍 pending。
5. **记账**：把 run 的 stdout 追加到 `data/daily.log`（launchd 已重定向）。

## 验收判据（可机械核对）

| 检查 | 期望 |
|---|---|
| preflight 在步骤 1 之后 | exit 0，`last=2026-12-11` |
| 步骤 3 之后 `forecast_ledger` 行数 | 4 |
| 四条 `issued_at` | `2026-12-14T07:20:00-05:00` |
| 四条 `target_date` | 12-15 / 12-21 / 12-29 / 2027-01-14 |
| `p_up` | 四条都是 0.5000（α=0，方向无信息） |
| 步骤 4 之后状态 | settled=1（H_CLOSE_1），pending=3 |

## 已知限制（不得在公开叙述中抹掉）

- `settle_and_score` 的 `calendar_coverage` 仍是 `NONE`：缺口检测依赖官方假日表导入，
  本次未做，意味着"某交易日缺数据"不会被自动报为 `orphan`。
- 期限缩放（σ→σ√h）未做：四个 horizon 区间宽度相同，这是 v0 刻意的最小假设。
- 预测为常数 0.5：本次发布的价值在于**证明链路可运行**，不含任何市场观点。
