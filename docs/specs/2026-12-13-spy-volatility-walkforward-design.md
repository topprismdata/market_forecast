# SPY 条件波动率研究：设计

**状态：待用户批准。批准前不写研究代码。**

## 0. 本文件回答的问题

`market_forecast` 已有：追加式账本、官方日历（2024–2028）、方案 D 结算口径、v0 对照物（α=0，`p_up≡0.5`，只有 σ̂₆₀ 随市场变化）。
缺的是**一个真正的科学研究对象**。本设计把它定死为：

> 历史信息能否持续改善 SPY **下一交易日条件尺度** $\sigma_T$ 的样本外预测质量，相对 60 日滚动标准差基线？

本轮只碰尺度。方向（$p_\mathrm{up}$）、厚尾形状、h≥5 都不在范围内。

## 1. 用户裁决（权威输入，不可在本计划中改）

| 编号 | 裁决 | 落点 |
|---|---|---|
| D1 | 标的 **SPY 单标的** | 研究库 `research.db` 只含 SPY |
| D2 | 历史 **15 年** | Yahoo `range=15y`，3,772 根，2011-12-12 → 2026-12-11 |
| D3 | 训练对象 **波动率/尺度** | 只替换 $\sigma_T$ 估计器 |
| D4 | 历史分工 **walk-forward** | 全部年份都当过一次样本外；另设盲期 |
| D5 | 早期 NYSE 日历 **官方取证** | Wayback `nyse.com/markets/hours-calendars` 年度快照逐年转录 |

## 2. 目标 / 非目标 / 反目标

**目标**
- 15 年 SPY OHLC 入研究库，带来源哈希与可得时点。
- 官方日历覆盖 2011–2026（逐年取证，缺失年份诚实标 `MISSING_OFFICIAL`）。
- 预注册 walk-forward 协议：窗口、网格、损失、判决门、bootstrap 参数全部先冻结。
- 实现并评估 M0（σ̂₆₀）/ M1（EWMA λ=0.94）/ M2（GARCH(1,1)）/ M3（GJR-GARCH(1,1)）。
- top-1-only 判决：`GAIN` / `NO_GAIN` / `INSUFFICIENT_EVIDENCE`，不顺延第 2 名。

**非目标**
- 不训练方向模型；`p_up=0.5` 不动。
- 不引入宏观、新闻、VIX、期权数据。
- 不改 ADR 0001 方案 D 的收益公式与结算路径。
- 不研究 h≥5、不做 Student-t / 偏度。
- 不新增运行时依赖（标准库 + numpy）。

**反目标**
- 全历史反复调参后仍称“样本外”。
- 把 Yahoo 会话集合反推的日历标成 OFFICIAL。
- 用确认窗上的最好候选当证据。
- 单日结论归因到模型（归因树默认 `NOISE`）。

## 3. 冻结的数据口径

### 3.1 价格：原始收盘 `close`，不用 `adjclose`

Yahoo 的 `adjclose` 是**以最新时刻为基准向前缩放**的全历史复权序列，所以它随新分红而整体改写。实测（2026-12-13，同一日两次抓取）：

- 同一根 bar 在 `range=15y` 与 `range=10y` 下的 `adjclose` 有 **1,764 / 2,514 处差异**（例如 2016-12-13：194.50598 vs 194.50601，浮点级但非全等）；`quote.close` 在两个 range 下**逐点完全相等**。
- 距最新数据越远，`adjclose` 与 `close` 差越大（2023 年之后仍有最大 19.25 的绝对值差，SPY 价格约 400–700）。
- 结论：`adjclose` 的值依赖抓取时刻与抓取范围，**不可复算**；`close` 不随抓取变。

因此：

- 收益与尺度一律用 `quote.close`（原始成交价）。
- SPY 在 2011–2026 **从未拆股**（实测 2006-01-01 = 127.66、2011-12-12 = 124.21、2026-12-11 = 705.29，无 x4/x10 断点），原始价内部一致。
- 分红在除息日造成真实负跳；这是**真实的价格变化**，不是数据缺陷。它们进入收益序列并计入 QLIKE。
- 该选择写进研究库 README 并作为限制声明：`PRICE_BASIS=RAW_CLOSE_DIVIDENDS_INCLUDED`。
- `available_at` 仍取 `16:05 ET`；研究回放不伪造实时发布。

### 3.2 研究库与生产库分离

`forecast_ledger` 的 `insert_forecast()` 有**不可绕过的守卫**（`ledger.py` L205 起）：`target_date` 的 bar 已在 `daily_observation` 里时，写入被拒。15 年历史 bar 全部入库后，walk-forward 的每一天的目标 bar 都“已实现”，**任何影子预测都写不进去**——这是正确的生产约束，不能为研究放宽。

因此新建 `data/research.db`：

```sql
-- 研究专用，schema 独立于生产账本；不参与生产结算
PRAGMA user_version = 1;
PRAGMA foreign_keys = ON;

CREATE TABLE bars_raw (            -- 原始 payload 落盘后的规范化视图
  asset_id TEXT NOT NULL,
  session_date TEXT NOT NULL,
  o REAL NOT NULL, h REAL NOT NULL, l REAL NOT NULL, c REAL NOT NULL,
  volume REAL,
  payload_sha256 TEXT NOT NULL,    -- 整个 range=15y payload 的 sha256
  fetched_at TEXT NOT NULL,
  available_at TEXT NOT NULL,      -- {date}T16:05:00-05:00 / -04:00（按当日 ET 偏移）
  PRIMARY KEY (asset_id, session_date)
);

CREATE TABLE session_calendar_sourced (  -- 逐年官方日历（来源级 provenance）
  asset_id TEXT NOT NULL,
  session_date TEXT NOT NULL,
  year INTEGER NOT NULL,
  source_url TEXT NOT NULL,
  source_capture_ts TEXT NOT NULL,   -- Wayback 14 位时间戳
  source_sha256 TEXT NOT NULL,
  PRIMARY KEY (asset_id, session_date, source_url)
);

CREATE TABLE calendar_year_status (      -- 每年取证状态，决定该年能否进 walk-forward
  year INTEGER PRIMARY KEY,
  status TEXT NOT NULL CHECK (status IN ('OFFICIAL','MISSING_OFFICIAL')),
  source_url TEXT, source_sha256 TEXT, note TEXT
);

CREATE TABLE walkforward_pred (          -- 每候选 × 每日一条，append-only
  run_id TEXT NOT NULL,
  arm TEXT NOT NULL CHECK (arm IN ('M0','M1','M2','M3')),
  issue_date TEXT NOT NULL,
  target_date TEXT NOT NULL,
  sigma REAL NOT NULL,             -- 预测标准差（>= 0）
  qlike REAL NOT NULL,
  realized_return REAL NOT NULL,
  in_test_window INTEGER NOT NULL CHECK (in_test_window IN (0,1)),
  PRIMARY KEY (run_id, arm, target_date)
);

CREATE TABLE walkforward_fit (           -- 每窗口 × 每 arm 的拟合记录（参数、收敛、迭代）
  run_id TEXT NOT NULL, arm TEXT NOT NULL, window_id TEXT NOT NULL,
  train_start TEXT, train_end TEXT, test_start TEXT, test_end TEXT,
  params_json TEXT NOT NULL, converged INTEGER NOT NULL,
  n_iter INTEGER, ll REAL, message TEXT,
  PRIMARY KEY (run_id, arm, window_id)
);

CREATE TABLE verdict (
  run_id TEXT PRIMARY KEY,
  prereg_sha256 TEXT NOT NULL,
  verdict TEXT NOT NULL CHECK (verdict IN ('GAIN','NO_GAIN','INSUFFICIENT_EVIDENCE')),
  top_arm TEXT NOT NULL,
  qlike_diff REAL NOT NULL,        -- top - M0，<0 为改善
  ci_lo REAL NOT NULL, ci_hi REAL NOT NULL,
  eras_json TEXT NOT NULL,         -- 各测试窗/分年差值
  written_at TEXT NOT NULL
);

-- 判决只允许写一次：UPDATE/DELETE 都被拒
CREATE TRIGGER verdict_single_write BEFORE UPDATE ON verdict
  BEGIN SELECT RAISE(ABORT,'verdict is single-write'); END;
CREATE TRIGGER verdict_no_delete BEFORE DELETE ON verdict
  BEGIN SELECT RAISE(ABORT,'verdict is single-write'); END;
CREATE TRIGGER pred_no_update BEFORE UPDATE ON walkforward_pred
  BEGIN SELECT RAISE(ABORT,'walkforward_pred is append-only'); END;
CREATE TRIGGER pred_no_delete BEFORE DELETE ON walkforward_pred
  BEGIN SELECT RAISE(ABORT,'walkforward_pred is append-only'); END;
```

**为什么不是 `forecast_ledger`（回答 spec v1 的“Builder check 第 4 条”）**：影子行被 `insert_forecast` 的 realized-target 守卫拒绝是设计如此；放宽它会让生产账本的“回顾式发布”防线出现破口。研究表与生产表并存、互不引用。

### 3.3 官方日历取证（2011–2023）

- 每年一条 Wayback 快照 URL + 抓取时间戳 + 文件 sha256 + 转录出的 10 个休市日。
- 页面结构为“Holiday × 年份”表，同时给两个年份（如 2015/2016）；**每一年只从覆盖该年的快照转录**，两份来源逐条等号才落库。
- 一个年份若拿不到能覆盖它的快照 → `calendar_year_status.status='MISSING_OFFICIAL'`，该年不进 walk-forward 判决，计入 `INSUFFICIENT_EVIDENCE` 的分母。
- 接口约定：`sessions_for_year(year)` 对**任何未经取证的年份**（含 2029 及以后、以及尚未取证的 2011–2023）返回 `None`，`year_status(year)` 返回 `MISSING_OFFICIAL`。未取证 ≠ 可派生，也不抛错。
- 2011–2026 全年的 `工作日 − 休市日` 必须与 Yahoo bar 集**双向等号**（当年 bar 完整时），否则导入失败。这是 2025-01-09 教训的直接推广。
- 2026 年当前不完整（数据止于 12-11），只做单向 `bars ⊆ sessions`。

## 4. 方法

### 4.1 目标与损失

$$Y_{T}=C_T/C_{E(T)}-1,\qquad z_T=Y_T/\hat\sigma_T,\qquad \mu\equiv0$$

$E(T)$ = 日历上 $T$ 的前一交易日（$T$ 即 07:25 发布日，收盘在 16:00 ET 之后才可得）。四臂只差 $\hat\sigma_T$。

主损失 **QLIKE（方差形式，越小越好）**：

$$L=\log\hat\sigma_T^2+\frac{Y_T^2}{\hat\sigma_T^2}$$

辅指标（不参与排序）：Pinball sum（$\mu\pm1.2816\hat\sigma$ 的 80% 区间）、80% 区间覆盖率、$z$ 的 std。

### 4.2 四臂定义（冻结）

| 臂 | 定义 | 参数 |
|---|---|---|
| M0 | $s_T^2=\frac{1}{59}\sum_{k=1}^{60}(Y_{T-k}-\bar Y)^2$，ddof=1 | 无 |
| M1 | $\lambda=0.94$，$s_T^2=(1-\lambda)\sum_{j\ge0}\lambda^j Y_{T-1-j}^2$，权重在首个 250 观测之前缺项归一化 | 无 |
| M2 | GARCH(1,1)：$Y_t=\sigma_t \varepsilon_t$，$\sigma_t^2=\omega+\alpha Y_{t-1}^2+\beta\sigma_{t-1}^2$ | 每次窗口重拟合 |
| M3 | GJR-GARCH(1,1)：$\sigma_t^2=\omega+\alpha Y_{t-1}^2+\gamma Y_{t-1}^2\mathbf 1[Y_{t-1}<0]+\beta\sigma_{t-1}^2$ | 每次窗口重拟合 |

M2/M3 的 GARCH 收益尺度：使用**百分比收益** $100\cdot Y_t$（$Y$ 量级约 0.01），数值稳定；$\hat\sigma_T$ 最后除以 100。

### 4.3 GARCH 拟合规范（自实现，无新依赖）

- 目标：Gaussian QMLE，$\log L=-\tfrac12\sum(\log\sigma_t^2+Y_t^2/\sigma_t^2)$，常数项丢弃（不影响 argmin）。
- 参数化：$\omega>0$ 由 $\omega=\exp(\tilde\omega)$ 变换；$\alpha,\beta\ge0$，$\alpha+\beta<1$；M3 加 $\gamma\ge0$，约束 $\alpha+\gamma/2+\beta<1$。
- 优化：Nelder–Mead（自实现，2 维/3 维参数量级），初值 $(\omega_0=0.01\bar Y^2,\alpha_0=0.08,\beta_0=0.90,\gamma_0=0.02)$；最多 2000 次迭代；收敛判据 simplex 尺寸 < 1e-8。
- 方差递归用 Python 循环（3,000 点 × 40 窗口 ≈ 12 万步，秒级）；不用 numpy 向量化以保确定性。
- 失败处理：不收敛或参数越界 → 该窗口 `converged=0`，该臂该窗口 **回退 M0 的 $\hat\sigma_T$** 并记录（回退是预注册规则，不事后另选）。
- **正控**（门禁，先于任何真实评估）：用已知参数 $(\omega,\alpha,\beta)$ 模拟 5,000 点，拟合后参数相对误差 < 20%，且 LL 不劣于真实参数下的 LL − 1e-3。正控不过 → M2/M3 不许进入评估。

### 4.4 Walk-forward 划分（预注册值）

- 起点：第 253 个交易日（M1 与 60 日窗所需预热）。
- 训练窗：**1,000** 个交易日；测试窗：**250** 个交易日；步长：**250** 个交易日（测试窗相邻、不重叠；训练窗随之滑动）。
- 参数只在训练窗内选；测试窗只读一次。
- 窗口表先冻结进 prereg（`windows` 数组：train_start/train_end/test_start/test_end），运行后不得增删。
- 各测试窗拼成 walk-forward 曲线；报告分年 QLIKE 差值（arm − M0）。
- 2011–2026 共约 3,772 − 253 = 3,519 个候选日；约 14 个测试窗。

### 4.5 统计门（预注册）

- 统计对象：每个测试日的 $d_T=L^{\mathrm{arm}}_T-L^{M0}_T$（越小越好）。
- 置信区间：**stationary block bootstrap**，块长平均 20 日（几何分布，$p=1/20$），10,000 次重采样，固定种子 `20261213`。
- 主门：top-1 臂的 $\sum d_T$ 对应均值 $\bar d<0$ 且 bootstrap **95% 上分位 < 0**。
- 次门：M2 或 M3 在测试窗层面击败 M0 的窗口数 ≥ 60%（各臂在 14 个窗口里，逐窗口比较 QLIKE）。
- 排序：**只按 walk-forward 全测试期的 QLIKE 均值**（并列按臂名字母序）。
- top-1 不过 → `NO_GAIN`；不许换第 2 名。
- `INSUFFICIENT_EVIDENCE`：`MISSING_OFFICIAL` 年份覆盖的测试日 > 测试日总数 20%，或 M2/M3 正控失败。

### 4.6 盲期前瞻

- 冻结日 = 本设计要求批准的日期（记为 `T_freeze`）。
- 盲期起点 = `T_freeze` 之后的第一个交易日；数据源仍为 Yahoo 日线。
- 首次判定：满 **24 个月 或 500 个交易日**（取先到）；指标与门同 §4.5，窗口改为盲期整体。
- 只判本轮 top-1；盲期内禁止改参、加候选、看中期停续。
- 明写功效：500 日上 QLIKE 差值的 SE 量级约 0.02–0.04，只能回答“是否明显背离”，不能回答“是否证明有效”。

## 5. 可复算与证据

- 原始 payload：`docs/research/spy-history/SPY_15y_<YYYYMMDD>.json`，sha256 记 README。
- 日历快照：`docs/research/nyse/`（沿用现有命名），每份文件 + sha256 + 覆盖年份。
- 预注册：`docs/research/volatility-walkforward-prereg-2026-12-13.json`（版本 + revision_log，追加新版本不改旧文件）。
- 运行产物：`docs/research/volatility-walkforward-run-<date>.json`（含 windows、params、per-day preds 摘要、verdict）+ 判决行写入 `verdict` 表。
- 独立复算门：`tools/verify_vol_research.py` 只读 `research.db` 重算 QLIKE 均值、bootstrap CI、判决，并与 `verdict` 表比对；不一致即 exit 1。

## 6. 风险与限制

- 无 2008；2020/2022 regime 差异必须在分年拆解里显现，不能只看全期均值。
- 分红造成的负跳是真实的，但会让“波动”含一份非风险成分；写入限制并作为后续（非本轮）研究对象。
- GARCH 自实现需正控；不收敛回退 M0 会**削弱**而非夸大候选，方向安全。
- Wayback 快照受页面改版影响；拿不到的年份诚实标缺失，不派生。

## 7. 默认由我定、你可推翻的实现选择

1. 研究库 `data/research.db` 与生产 `data/ledger.db` 分离（理由见 §3.2）。
2. 价格用原始 `close`（理由见 §3.1）。
3. GARCH 自实现 + 正控，不引入 `arch`。
4. QLIKE 用方差形式。
5. walk-forward 参数 1,000/250/250、bootstrap 块长 20、10,000 次、种子 `20261213`。
