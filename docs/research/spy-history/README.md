# SPY 15 年双轨研究（尺度 + 方向）

研究产物，不参与生产结算。生产账本在 `data/ledger.db`，本研究只用 `data/research.db`，
`src/research/` 不引用 `src/ledger/` 的任何写路径（由 `tests/research/test_isolation.py` 断言）。

## 1. 数据

| 项 | 值 |
|---|---|
| 标的 | SPY（单标的） |
| 快照 | Yahoo Finance chart API `range=15y&interval=1d` |
| 落盘 | `data/SPY_15y_20261213.json`（417,046 B） |
| payload sha256 | `6759ecf3b5ca7f9196df1eb2b6d9559bf69d0de8fd1b62c17718e448107abdab` |
| bars | **3,772**（2011-12-12 .. 2026-12-11，ET 日期） |
| 价格基准 | **`quote.close`**（raw close）；`adjclose` 不用——同一 bar 的 adjclose 在 range=15y 与 10y 间有 1764/2514 处差异，`close` 逐点相等 |
| 已知限制 | SPY 2011–2026 无拆股；**分红在除息日造成负跳，计入收益**（`RAW_CLOSE_DIVIDENDS_INCLUDED`），不剔除 |

导入：`python3 tools/fetch_spy_history.py --save-only` 落 payload，
显式导入 `data/research.db` 的 `bars_raw`；`import_bars` 对已存 sha 幂等，
对**不同** sha 拒绝写入（`payload changed: use a new research DB`）——保证可复算。

## 2. 日历证据

逐年来源、快照时间戳、逐行转录与 sha256 见 `docs/research/nyse/history-2011-2023.md`。

| 年份 | 状态 | 一次性休市 |
|---|---|---|
| 2011 | OFFICIAL（部分年，库内自 12-12） | — |
| 2012–2024 | OFFICIAL | 2012: `SANDY_TIER_B`（10-29/30，Euronext PR，Tier B，用户裁决 D7）<br>2018: `BUSH_DEC5_TIER_A`（12-05，ICE PR PDF） |
| 2025 | OFFICIAL | `JAN9_MOURNING_TIER_A`（Carter 国葬，ICE PR） |
| 2026 | OFFICIAL（部分年，库内自 01-01 至 12-11） | — |

**闸门**（`fetch_spy_history.check_calendar_gate`，导入后执行）：
`工作日 − HOLIDAY_TABLE[year]` 与 `bars_raw` 该年会话集**双向等号**。
2011 / 2026 为部分年：只在 payload 实际覆盖窗口（含两端，
`record_calendar_history.WINDOWS`：2011→12-12..12-31，2026→01-01..12-11）内做双向等号；
其余年份全年双向等号。多一天（幽灵交易日）或缺一天都 `SystemExit`。
实测 2012–2025 全 EQUAL；Sandy 与 Bush 的 PR 归档
仍记 PENDING（CDX 抓取被限流，确切错误日志在 md 里），这两天由 bars 等号独立锁定。

## 3. 预注册

`docs/research/volatility-walkforward-prereg-2026-12-13.json`
sha256 = `53a10208a872d180e7b58d76d25c14ca0e29fba49ff9f229d77f2863e9845cc1`

- 预热 253 / 训练 1000 / 测试 250 / 步长 250 → **10 个不重叠测试窗**
  （w00 测试期 2016-12-02..2017-11-29；w09 测试期 2025-11-14..2026-11-12）
- bootstrap：stationary block，`block_mean=20`，`n=10000`，`seed=20261213`
- 门：均值差 < 0、95% 上分位 < 0、窗口胜率 ≥ 60%（=10 窗里 ≥ 6）

## 4. 结果（run `r20261214c`）

### 尺度轨（QLIKE，方差形式 `log σ² + Y²/σ²`，越小越好）

run_id = `r20261214c_scale`（每臂 **2,500** = 10 窗口 × 250 测试日）。

| 臂 | 平均 QLIKE | 预测数 |
|---|---|---|
| M0（60 日样本标准差） | −8.2365 | 2,500 |
| M1（EWMA λ=0.94） | −8.3709 | 2,500 |
| M2（GARCH(1,1)） | −8.4200 | 2,500 |
| **M3（GJR-GARCH(1,1)）** | **−8.4530** | 2,500 |

判决：**GAIN**，top-1 = **M3**，`primary_diff = −0.2165`（M3 − M0），
95% CI [−0.3749, −0.0870]，窗口胜率 **0.7**（10 窗里 7 窗更好）。

分窗差值（M3 − M0）：w00 +0.060｜w01 −0.618｜w02 −0.301｜w03 −0.500｜w04 −0.118｜
w05 +0.070｜w06 +0.0002｜w07 −0.136｜w08 −0.455｜w09 −0.166。
分年：2016 +0.144、2017 +0.058、2018 −0.613、2019 −0.325、2020 −0.532、2021 −0.070、
2022 +0.074、2023 −0.009、2024 −0.114、2025 −0.468、2026 −0.190。

GARCH 拟合：20/20 窗口（M2、M3 各 10）全部收敛，无回退；M2 迭代 113–152，M3 190–546。
运行器在写下任何预测前先跑**正控**（spec §4.3：参数 20% + LL ≥ LL(true)−1e-3 + GJR γ 30%），
不过即 `SystemExit`；且拒绝在没有冻结预注册（含 `prereg_sha256`）的情况下运行。

### 方向轨（Brier，越小越好）

run_id = `r20261214c_dir`（每臂 **2,500**）。

| 臂 | 平均 Brier | 预测数 |
|---|---|---|
| **BASE（250 日滚动上涨比例）** | **0.2477** | 2,500 |
| LR8（8 特征 L2 逻辑回归） | 0.2515 | 2,500 |

判决：**NO_GAIN**。排序首名是 BASE 本身（基线胜出），
按本节末尾的 `top_arm` 约定，`top_arm` 记候选 LR8，
`primary_diff = +0.0038`（LR8 − BASE，**更差**），95% CI [+0.0011, +0.0066]，
窗口胜率 0.0，校准斜率 **−0.039**（远出 [0.5, 1.5]）。

**结论强度（spec §4.5c）**：15 年 h=1 方向检验独立点约 3,519，
这一轮只能分辨「明显改善」与「无改善」，**不能**分辨微弱改善；
NO_GAIN 不等于「无预测力」，只等于「本候选相对滚动基线没有可测的改善」。

### 记法约定（`top_arm`）

`top_arm` 一律记 **被检验的候选臂**（尺度轨取 M0 之外 QLIKE 最低者，方向轨取 LR8），
即使候选输给基线也照记，`primary_diff` 保留符号（<0 为优于基线）。
因此 `DIRECTION / NO_GAIN / top_arm=LR8 / primary_diff=+0.0038` 读作
「候选 LR8 相对基线更差 0.0038」，不等于「基线是候选」。
尺度轨的 top-1 语义不受影响（M3 既是最低 QLIKE 也胜基线）。

### 两轮历史

| run_id | 用途 | 状态 |
|---|---|---|
| `r20261214_scale` / `r20261214_dir` | 首轮，判决逻辑缺校准斜率门 | **被取代**（保留为历史行，`verdict` 单写不可改） |
| `r20261214b_scale` / `r20261214b_dir` | 加校准门后重跑 | 已被取代；与首轮一致 |
| `r20261214c_scale` / `r20261214c_dir` | 正控门并入运行器 + 强制加载冻结预注册 | **本文档引用**；三次数值逐位一致 |

## 5. 复算

```bash
python3 tools/write_prereg.py                      # 生成/校验预注册
python3 tools/run_walkforward.py --run-id rXXXX     # 双轨运行 + 判决
python3 tools/verify_vol_research.py --run-id rXXXX_scale --track SCALE
python3 tools/verify_vol_research.py --run-id rXXXX_dir   --track DIRECTION
```

`verify_vol_research.py` 只读 `research.db`，从 `walkforward_pred` 重算均值、CI、
窗口胜率、校准斜率与判决，与 `verdict` 行逐项比对；不一致 exit 1。
本次 run 两个 track 均输出 `OK: verdict reproduced`。

复算完成后落盘**复算工件** `docs/research/volatility-walkforward-run-<run_id>.json`
（含复算值——判决 / CI / 各臂均值 / 分窗差值 / 胜率 / 校准斜率——与 prereg sha；
`--artifact-dir` 可覆盖目录）。`verdict` 行不存在 → 打印 MISSING、exit 1，不写工件；
比对不符 → 打印 MISMATCH、exit 1，工件仍落盘供取证。

CI（`.github/workflows/research-gate.yml`）在每次 push 上复现同一链条：从已提交
payload 重建研究库 → 双轨运行 → 两条复算门 → 工件与已提交版本逐字段比对
（字符串/verdict 精确，float 相对容差 1e-6——跨平台浮点非位级可复现，
实测 CI 偏差 ~5e-8；同平台重建逐字节一致）→ 两条负控（删空日历取证行须触发
M4 门；篡改 verdict 行须被复算门拒），由 `tools/ci_research_gate.py` 执行。

## 6. 复现注意

- 研究库 `data/research.db` 与 payload 均 **gitignored**（`*.db`），只提交脚本、测试、
  预注册与本文档；重跑需先 `--save-only` 拉 payload 再显式导入。
- **离线导入**：`python3 tools/fetch_spy_history.py --from-file data/SPY_15y_YYYYMMDD.json`
  ——不重新联网、不再落盘；`fetched_at` 取 payload 的 `meta.regularMarketTime`
  （epoch→UTC ISO），缺失则退化为源文件 mtime。导入后同样过日历闸。
- `verdict` 表单写（UPDATE/DELETE 触发器拒绝）。重跑必须用新 `run_id`。
- 测试 fixture（`tests/research/conftest.py`）的**日期是官方日历会话**，价格是固定种子随机游走——
  测试只验证机制，不验证市场结论。
