# SPY 条件尺度 + 方向 walk-forward 研究 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 SPY 15 年日线上，用同一组预注册 walk-forward 窗口跑两条独立轨道：尺度轨（σ̂₆₀ / EWMA / GARCH / GJR，QLIKE 判决）与方向轨（滚动历史上涨比例基线 vs 8 特征 L2 逻辑回归，Brier 判决），各自 top-1-only 出可复算判决。

**Architecture:** 研究侧完全独立于生产账本：原始 Yahoo payload 落盘 → `data/research.db` 三张数据表（bars_raw / 日历 provenance / 年度取证状态）+ 三张研究表（walkforward_pred / walkforward_fit / verdict，均带 `track` 列）→ 尺度四臂 + 方向两臂 → walk-forward 运行器 → 双轨判定与独立复算门。生产 `data/ledger.db` 与 `src/ledger/` 只被读取（复用 `calendar.py` 的年份结构约定），不改一行。

**Tech Stack:** Python 3.13 标准库 + numpy 2.x（已装）；pytest；SQLite。无新增依赖。

**Spec:** `docs/specs/2026-12-13-spy-volatility-walkforward-design.md`

## Global Constraints

- 价格基准：Yahoo `quote.close`（原始成交价），**禁止** `adjclose`。
- 收益口径：$Y_T=C_T/C_{E(T)}-1$，$E(T)$ = 官方日历上 $T$ 的前一交易日。
- 研究库路径：`data/research.db`；生产库 `data/ledger.db` 只读。
- 不得修改 `src/ledger/*.py` 与 `src/ledger/schema.sql`。
- GARCH/GJR 必须自实现；正控（合成序列参数恢复）先于任何真实评估。
- 全部预注册值（窗口 1000/250/250、预热 253、bootstrap 块长 20、10,000 次、种子 `20261213`、门 $\bar d<0$ 且 95% 上分位 < 0）不得在运行后改。
- 依赖：仅标准库 + numpy + pytest。不得引入 scipy / arch / pandas。
- 任何“未取到官方日历的年份”必须标 `MISSING_OFFICIAL`，不得用派生值冒充。
- 2012 Sandy 两天记 `SANDY_TIER_B`（用户裁决 D7）：接受 Tier B 证据，不阻断判决。
- 方向轨特征**恰好 8 个**，顺序与定义照抄 spec §4.5b；不得增删或在运行后改动。
- 方向轨判决只与**滚动历史上涨比例基线**比，不与 0.5 比。

## Review Focus

1. **前视泄漏**：`walkforward_pred` 的某日预测若用到了该日或之后的收盘，QLIKE 会虚假变好 → Task 7 用“打乱未来价格不影响过去预测”的测试钉死。
2. **Yahoo 价格口径**：混用 `adjclose` 会让历史收益不可复算 → Task 2 用 payload 内 `close` 与 `adjclose` 并存断言只取 `close`。
3. **日历幽灵日**：官方表多一天/少一天会让 $E(T)$ 错位 → Task 4 用双向等号 + 2025-01-09 类特例钉死。
4. **GARCH 静默失效**：优化器返回未收敛参数却当成功 → Task 5 要求 converged=0 回退 M0 且被记录。
5. **判决改写**：verdict 表能被 UPDATE 就等于可以事后翻案 → Task 3 用触发器负例钉死。

---

### Task 1: 研究库 schema 与打开方式

**Review:** per-task — data migration / persisted format

**Files:**
- Create: `src/research/schema.sql`
- Create: `src/research/__init__.py`
- Create: `src/research/db.py`
- Test: `tests/research/test_research_db.py`

**Interfaces:**
- Produces: `research.db.open_research(path: str | Path, *, create: bool = True) -> sqlite3.Connection`；常量 `SCHEMA_VERSION = 1`。
- Produces: 表 `bars_raw, session_calendar_sourced, calendar_year_status, walkforward_pred, walkforward_fit, verdict`（列定义照抄 spec §3.2）。
- Produces: `tests/research/conftest.py` 提供 `_seeded_db(tmp_path, n=3772)`：用 `nyse_hist.sessions_for_year` 生成会话日期、价格用固定种子随机游走，供 Task 6/7/8 复用（避免每个测试自建）。

- [ ] **Step 1: 写失败测试**

```python
def test_schema_tables_and_triggers(tmp_path):
    conn = open_research(tmp_path / "r.db")
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"bars_raw", "session_calendar_sourced", "calendar_year_status",
            "walkforward_pred", "walkforward_fit", "verdict"} <= names
    for t in ("walkforward_pred", "walkforward_fit", "verdict"):
        cols = {r[1] for r in conn.execute(f"PRAGMA table_info({t})")}
        assert "track" in cols, t
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION

def test_verdict_is_single_write(tmp_path):
    conn = open_research(tmp_path / "r.db")
    conn.execute("INSERT INTO verdict VALUES ('SCALE','run1','h','NO_GAIN','M2',0.01,0.0,0.02,'{}','2026-12-13T00:00:00Z')")
    with pytest.raises(sqlite3.IntegrityError, match="single-write"):
        conn.execute("UPDATE verdict SET verdict='GAIN' WHERE run_id='run1'")
    with pytest.raises(sqlite3.IntegrityError, match="single-write"):
        conn.execute("DELETE FROM verdict WHERE run_id='run1'")
    # 两轨可以各写一条同 run_id 的判决
    conn.execute("INSERT INTO verdict VALUES ('DIRECTION','run1','h2','NO_GAIN','BASE',0.0003,-0.001,0.002,'{}','2026-12-13T00:00:00Z')")

def test_pred_is_append_only(tmp_path):
    conn = open_research(tmp_path / "r.db")
    conn.execute("INSERT INTO walkforward_pred VALUES ('SCALE','run1','M0','2020-01-02','2020-01-02',0.01,0.5,NULL,NULL,0.01,1)")
    conn.execute("INSERT INTO walkforward_pred VALUES ('DIRECTION','run1','LR8','2020-01-02','2020-01-02',NULL,NULL,0.53,0.2209,0.01,1)")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute("UPDATE walkforward_pred SET sigma=1.0")
```

- [ ] **Step 2: 跑测试确认失败**

Run: `pytest tests/research/test_research_db.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'research'`

- [ ] **Step 3: 实现**

`src/research/schema.sql` 照抄 spec §3.2 的 DDL（含 4 个触发器）。
`src/research/db.py`：

```python
SCHEMA_VERSION = 1
def open_research(path, *, create=True) -> sqlite3.Connection:
    # 不存在且 create=False → FileNotFoundError
    # 新建时 executescript(schema.sql)，PRAGMA user_version 设 1
    # 存在但 user_version != 1 → RuntimeError（不许静默迁移）
    # PRAGMA foreign_keys=ON；row_factory 保持默认 tuple
```

- [ ] **Step 4: 跑测试确认通过**

Run: `pytest tests/research/test_research_db.py -v` → 3 passed

- [ ] **Step 5: 提交**

```bash
git add src/research tests/research/test_research_db.py
git commit -m "feat(research): isolated research DB schema with append-only guards"
```

---

### Task 2: 15 年 SPY payload 拉取与规范化导入

**Files:**
- Create: `tools/fetch_spy_history.py`
- Test: `tests/research/test_fetch_history.py`

**Interfaces:**
- Consumes: `research.db.open_research`
- Produces: `fetch(range_: str = "15y") -> dict`（原始 payload，带 `User-Agent`，失败重试 3 次退避 2s）
- Produces: `payload_sha256(payload: dict) -> str`（`json.dumps(sort_keys=True)` 的 sha256）
- Produces: `normalize(payload: dict) -> list[Bar]`，`Bar = NamedTuple(session_date, o, h, l, c, volume)`；时区 America/New_York；**只取 `quote.close`**；OHLC 任一为 None 的 bar 跳过并计数
- Produces: `save_payload(payload, outdir: Path) -> Path`（`SPY_15y_YYYYMMDD.json`）
- Produces: `import_bars(conn, bars, payload_sha, fetched_at, asset="SPY") -> int`（幂等：同 sha 已存在则 0 行新增）

- [ ] **Step 1: 写失败测试（网络打桩，不联网）**

```python
SAMPLE = {"chart": {"result": [{"timestamp": [<t1>, <t2>],
    "indicators": {"quote": [{"open": [1.0, None], "high": [2.0, 2.0],
                              "low": [0.5, 0.5], "close": [1.5, 9.9], "volume": [100, 200]}],
                   "adjclose": [{"adjclose": [1.2, 7.7]}]}}]}}

def test_normalize_uses_raw_close_not_adjclose():
    bars = normalize(SAMPLE)
    assert len(bars) == 1              # 第二根 OHLC 缺 open → 跳过
    assert bars[0].c == 1.5            # 不是 1.2

def test_normalize_uses_new_york_date():
    # t1 对应 UTC 2011-12-13 01:00 → ET 2011-12-12
    assert normalize(SAMPLE)[0].session_date == "2011-12-12"

def test_import_is_idempotent(tmp_path):
    conn = open_research(tmp_path / "r.db")
    bars = normalize(SAMPLE)
    assert import_bars(conn, bars, "shaX", "2026-12-13T00:00:00Z") == 1
    assert import_bars(conn, bars, "shaX", "2026-12-13T00:00:00Z") == 0
    assert conn.execute("SELECT COUNT(*) FROM bars_raw").fetchone()[0] == 1

def test_import_rejects_silent_overwrite_on_new_snapshot(tmp_path):
    conn = open_research(tmp_path / "r.db")
    import_bars(conn, normalize(SAMPLE), "shaA", "2026-12-13T00:00:00Z")
    with pytest.raises(RuntimeError, match="payload changed"):
        import_bars(conn, normalize(SAMPLE), "shaB", "2026-12-14T00:00:00Z")
```

- [ ] **Step 2: 跑测试确认失败**

Run: `pytest tests/research/test_fetch_history.py -v` → FAIL（`No module named 'fetch_spy_history'`）

- [ ] **Step 3: 实现 `tools/fetch_spy_history.py`**

`normalize` 用 `datetime.fromtimestamp(ts, UTC).astimezone(ZoneInfo("America/New_York")).date().isoformat()`。
`--save-only` 只落盘 payload 并打印 bars/sha/日期跨度，**不建库、不导入**；导入是 Task 4/6 之后的显式步骤（`import_bars` 由测试与后续任务调用，本任务不联网写库）。
`import_bars` 先 `SELECT DISTINCT payload_sha256 FROM bars_raw`：空 → 写；相同 → 返回 0；不同 → `RuntimeError("payload changed: use a new research DB")`（15 年历史被新快照重写会破坏可复算，宁可拒绝）。
`available_at`：按当日 ET 偏移写 `f"{d}T16:05:00{dst_offset}"`，DST 由 `datetime.combine(date, time(16,5), tzinfo=ET).utcoffset()` 取。

**导入后的日历闸（本任务必做，防止 Task 3 的“已知项”被误当成“全集”）**：对每个已预填年份，`工作日 − HOLIDAY_TABLE[year]` 必须与 `bars_raw` 该年会话集**双向等号**；2026 年（数据不完整）只做 `bars ⊆ sessions`。不等即 `SystemExit`，并打印差集。实际等号结果写入 `docs/research/nyse/README.md` 的取证表。

- [ ] **Step 4: 跑测试 + 一次真实拉取（人工核对）**

Run: `pytest tests/research/test_fetch_history.py -v` → 4 passed
Run: `python3 tools/fetch_spy_history.py --save-only` → 落盘 payload，打印 `bars=N sha256=… 2011-12-12..2026-12-11`；N 必须为 3772±0（实测 3772，若不同先查清再继续）。

- [ ] **Step 5: 提交**

```bash
git add tools/fetch_spy_history.py tests/research/test_fetch_history.py
git commit -m "feat(research): SPY 15y payload fetch/normalize (raw close, ET dates)"
```

---

### Task 3: 逐 KB 官方休市日表与年度状态

**Files:**
- Create: `src/research/nyse_hist.py`
- Modify: `src/ledger/calendar.py`（**只读引用**，不改）
- Test: `tests/research/test_nyse_hist.py`

**Interfaces:**
- Produces: `HOLIDAY_TABLE: dict[int, frozenset[str]]`，覆盖 2011–2028：2024–2028 直接引用 `ledger.calendar.NYSE_HOLIDAYS`；2011–2023 为本文件硬编码，逐条来自 `docs/research/nyse/history-2011-2023.md`（Task 4 产出；本任务先用占位注释，测试只校验结构）。
- Produces: `sessions_for_year(year: int) -> list[str] | None`（未取证年份返回 `None`，不抛错、不派生）
- Produces: `year_status(year: int) -> str`（`OFFICIAL` / `MISSING_OFFICIAL`）

- [ ] **Step 1: 写失败测试**

```python
# 两份快照都只核实到年份，没核实「整年休市日全集」：
# 2014–2016 的「工作日 − 表内休市日」必须与 Yahoo 会话数逐日等号后才可信，
# 等号由 Task 4 的 cross_check_year 完成。本任务只钉住已知的必含项与必不含项。
def test_prefilled_years_contain_published_holidays():
    for d in ("2014-01-01", "2014-04-18", "2014-11-27"):
        assert d in HOLIDAY_TABLE[2014]
    for d in ("2015-07-03", "2015-12-25"):          # observed 日期写在页面上
        assert d in HOLIDAY_TABLE[2015]
    for d in ("2016-12-26", "2016-03-25"):          # 2016 圣诞 observed 12/26；Good Friday
        assert d in HOLIDAY_TABLE[2016]
    # 页面给的是「Holiday × 年份」两列，行数固定：新年/MLK/华盛顿/耶稣受难/阵亡/独立/劳工/感恩/圣诞
    assert len(HOLIDAY_TABLE[2014]) >= 9
    assert HOLIDAY_TABLE[2015] == frozenset({"2015-01-01", "2015-01-19", "2015-02-16",
        "2015-04-03", "2015-05-25", "2015-07-03", "2015-09-07", "2015-11-26", "2015-12-25"})
    assert HOLIDAY_TABLE[2016] == frozenset({"2016-01-01", "2016-01-18", "2016-02-15",
        "2016-03-25", "2016-05-30", "2016-07-04", "2016-09-05", "2016-11-24", "2016-12-26"})
    for y in (2011, 2012, 2013, 2017, 2018, 2019, 2020, 2021, 2022, 2023):
        assert y not in HOLIDAY_TABLE, f"{y} 尚无官方证据，不得预填"

def test_unevidenced_year_returns_none():
    assert sessions_for_year(2029) is None
    assert year_status(2029) == "MISSING_OFFICIAL"
    assert sessions_for_year(2011) is None      # 尚无官方证据
    assert year_status(2011) == "MISSING_OFFICIAL"

def test_2024_2028_delegates_to_ledger_table():
    from ledger.calendar import NYSE_HOLIDAYS
    for y in (2024, 2025, 2026, 2027, 2028):
        assert HOLIDAY_TABLE[y] == NYSE_HOLIDAYS[y]
```

- [ ] **Step 2: 跑测试确认失败** → `ImportError`

- [ ] **Step 3: 实现**

`HOLIDAY_TABLE` 2011–2023 的条目**只能**来自实际抓取过的 Wayback 正文。本次会话抓取并逐行读过两份：

| 快照 | 页面声明 | 该快照可核实的年份 |
|---|---|---|
| `web.archive.org/web/20141124052340/https://www.nyse.com/markets/hours-calendars` | "for 2014 and 2015" | 2014, 2015 |
| `web.archive.org/web/20150616150622/https://www.nyse.com/markets/hours-calendars` | "for 2015 and 2016" | 2015, 2016 |

故本任务**只预填 2014、2015、2016**（2014/2015 两列在两份快照里重叠且逐条一致）。其余 2011–2013、2017–2023 **一律不写入 key**。

两个会毁掉取证的事实，必须记在这里：

- `20140822151224` 抓取是**空壳页**（正文只剩页脚），不能当证据；CDX 显示该 URL 在 2014-08 之前**没有任何 200 快照** → **2011 年当前无官方证据**。
- 因此 15 年数据里 2011–2013 若最终拿不到官方日历，将按 spec §4.5 计入 `INSUFFICIENT_EVIDENCE` 的缺口，而不是被派生值填平。

- [ ] **Step 4: 跑测试** → 3 passed

- [ ] **Step 5: 提交**

```bash
git add src/research/nyse_hist.py tests/research/test_nyse_hist.py
git commit -m "feat(research): historical NYSE holiday table with explicit MISSING_OFFICIAL years"
```

---

### Task 4: 2011–2023 官方日历取证与转录

**Files:**
- Create: `docs/research/nyse/history-2011-2023.md`（来源表 + 逐条转录 + sha256）
- Create: `tools/record_calendar_history.py`
- Modify: `src/research/nyse_hist.py`（补齐年份）
- Test: `tests/research/test_calendar_history_import.py`

**Interfaces:**
- Consumes: `research.db.open_research`、`nyse_hist.HOLIDAY_TABLE`
- Produces: `record_calendar(conn, year, sessions, source_url, capture_ts, sha256) -> int`（写 `session_calendar_sourced` 与 `calendar_year_status`）
- Produces: `cross_check_year(conn, year) -> None`：该年 bars 与 sessions **双向等号**，不等即 `SystemExit`

- [ ] **Step 1: 取证（人工，写入 md）**

侦察已完成，**逐年快照清单**（全部经 Wayback CDX 核实存在）：

| 年 | 源 | Wayback 时间戳 |
|---|---|---|
| 2011 | `nyse.com/about/newsevents/1176373643795.html`（列 2011/2012/2013） | `20110628080544` |
| 2012–2014 | `nyx.com/en/holidays-and-hours/nyse` | `20120407071631`（另 `20130112011015` 交叉） |
| 2014 | `nyse.com/markets/hours-calendars`（列 2014/2015） | `20141124052340` |
| 2015 | 同上（列 2015/2016） | `20150412073024` |
| 2016 | 同上（列 2016/2017） | `20160605000702` |
| 2017 | 同上（列 2017/2018/2019） | `20170802021510` |
| 2018 | 同上（列 2018/2019/2020） | `20181003172548` |
| 2019 | 同上（列 2019/2020/2021） | `20190721110639` |
| 2020 | 同上（列 2020/2021/2022） | `20200307132409` |
| 2021 | 同上（列 2021/2022/2023） | `20211206135816` |
| 2022 | 同上（列 2022/2023/2024） | `20220303220146` |
| 2023 | 同上（列 2023/2024/2025） | `20230305220824` |

注意：`hours-calendars` 的 **2014-08-22 与 2014-10-07 抓取没有正文表格**（内容由 JS 注入），2014 必须用 `20141124052340`。

临时休市（滚动表永不收录）：

| 日期 | 来源 | 归档 |
|---|---|---|
| 2012-10-29/30 Sandy | Euronext PR《trading volumes for October 2012》 | Wayback `20220816134905`；等级 **Tier B**（用户裁决 D7） |
| 2018-12-05 Bush 国葬 | ICE PR PDF | Wayback `20251024231739`；Tier A |

`curl` 每份落盘到 `docs/research/nyse/<name>-wayback-<ts>.html`，记 sha256，再从正文表格逐行转录到 md（每行注明来自哪份快照）。

- [ ] **Step 2: 写失败测试**

```python
def test_sandy_marked_tier_b_not_missing(tmp_path):
    conn = open_research(tmp_path / "r.db")
    _seed_2012_bars(conn)                       # 250 根真实 2012 会话
    record_calendar(conn, 2012, _sessions_2012_incl_sandy(), "u", "20220816134905", "sha")
    row = conn.execute("SELECT status, note FROM calendar_year_status WHERE year=2012").fetchone()
    assert row == ("OFFICIAL", "SANDY_TIER_B")

def test_cross_check_rejects_ghost_session(tmp_path):
    conn = open_research(tmp_path / "r.db")
    sessions = ["2019-06-03", "2019-06-04"]
    record_calendar(conn, 2019, ["2019-06-03"], "u", "ts", "sha")
    conn.executemany("INSERT INTO bars_raw VALUES ('SPY',?,1,1,1,1,100,'p','t','a')",
                     [("2019-06-03",)])
    cross_check_year(conn, 2019)          # 日历少一天但库也少一天 → 通过
    with pytest.raises(SystemExit, match="不等"):
        record_calendar(conn, 2019, ["2019-06-03", "2019-06-04"], "u", "ts", "sha")
        conn.executemany("INSERT INTO bars_raw VALUES ('SPY',?,1,1,1,1,100,'p','t','a')", [("2019-06-04",)])
        cross_check_year(conn, 2019)
```

- [ ] **Step 3: 跑测试确认失败** → `ImportError`

- [ ] **Step 4: 实现 + 导入**

Run: `python3 tools/record_calendar_history.py data/research.db SPY`（写全部已取证年份，逐年内调 `cross_check_year`）。任何一年比对失败 → 停，不写后续年份。

- [ ] **Step 5: 提交**

```bash
git add docs/research/nyse/history-2011-2023.md docs/research/nyse/*.html tools/record_calendar_history.py src/research/nyse_hist.py tests/research/test_calendar_history_import.py
git commit -m "feat(research): official NYSE calendar provenance for 2011-2023"
```

---

### Task 5: 四臂尺度估计器（含 GARCH 正控）

**Review:** per-task — concurrency-free but numerically load-bearing optimization

**Files:**
- Create: `src/research/scales.py`
- Test: `tests/research/test_scales.py`

**Interfaces:**
- Consumes: 无（纯 numpy）
- Produces: `sigma_m0(y: np.ndarray, i: int, window=60) -> float`（用 `y[i-window:i]`）
- Produces: `sigma_m1(y: np.ndarray, i: int, lam=0.94, warmup=250) -> float`
- Produces: `fit_garch(returns_pct: np.ndarray, gjr: bool = False) -> FitResult`，`FitResult = NamedTuple(params: dict, converged: bool, n_iter: int, ll: float, message: str)`
- Produces: `garch_sigma_path(returns_pct, params, gjr) -> np.ndarray`（与输入等长的条件标准差路径）
- Produces: `sigma_m2_or_m3(y_train, y_forecast_next, gjr) -> tuple[float, FitResult]`（用训练段拟合，预测训练段之后第一日的 σ）

- [ ] **Step 1: 写正控与结构测试**

```python
def _sim(w=0.02, a=0.08, b=0.90, g=0.0, n=5000, seed=7):
    rng = np.random.default_rng(seed)
    r = np.zeros(n)
    s2 = w / (1 - a - b)
    for t in range(1, n):
        z = rng.standard_normal()
        s2 = w + a * r[t-1]**2 + g * r[t-1]**2 * (r[t-1] < 0) + b * s2
        r[t] = np.sqrt(s2) * z
    return r, (w, a, b, g)

def test_garch_recovers_known_params():
    r, truth = _sim()
    fit = fit_garch(r)
    assert fit.converged
    for k, v in zip(("w", "a", "b"), truth[:3]):
        assert abs(fit.params[k] - v) / v < 0.20, (k, fit.params[k], v)
    # spec §4.3 第二道门：拟合的 LL 不得劣于真实参数下的 LL − 1e-3
    assert _ll(fit.params, r) >= _ll(dict(zip(("w", "a", "b"), truth[:3])), r) - 1e-3

def test_gjr_finds_asymmetry():
    r, truth = _sim(a=0.02, g=0.10, b=0.88)
    fit = fit_garch(r, gjr=True)
    assert fit.converged and abs(fit.params["g"] - 0.10) / 0.10 < 0.30

def test_degenerate_series_not_converged():
    with pytest.warns(RuntimeWarning):       # 除零由 numpy 发出，不吞掉
        fit = fit_garch(np.zeros(500))       # 无波动 → 不可识别
    assert fit.converged is False

def test_m0_matches_sample_std_and_ignores_future():
    past = np.array([0.01, -0.02, 0.03, -0.01, 0.02, -0.03, 0.015, -0.005])
    y = np.r_[np.zeros(2), past, np.full(50, 5.0)]          # 未来被污染
    i = 2 + len(past)
    expect = float(np.std(past, ddof=1))                      # 均值已减，ddof=1
    assert sigma_m0(y, i, window=len(past)) == pytest.approx(expect, rel=1e-12)
    y2 = y.copy(); y2[i:] = 1.0                               # 未来再改一次
    assert sigma_m0(y2, i, window=len(past)) == pytest.approx(expect, rel=1e-12)
    assert sigma_m0(np.full(20, 0.01), 10) == pytest.approx(0.0, abs=1e-15)   # 常数窗 → 0，不是 RMS
```

- [ ] **Step 2: 跑测试确认失败** → `ImportError`

- [ ] **Step 3: 实现 `scales.py`**

Nelder–Mead（自实现，支持 2/3 维）、参数变换（$\omega=\exp$）、约束惩罚（越界 → LL = +inf）。正控阈值照 spec §4.3。

- [ ] **Step 4: 跑测试** → 4 passed；若正控不过，先修优化器，**不许**放宽阈值

- [ ] **Step 5: 提交**

```bash
git add src/research/scales.py tests/research/test_scales.py
git commit -m "feat(research): M0/M1 estimators and self-implemented GARCH(1,1)/GJR-GARCH with positive control"
```

---

### Task 6: 预注册文件生成与哈希锚定

**Files:**
- Create: `tools/write_prereg.py`
- Create: `docs/research/volatility-walkforward-prereg-2026-12-13.json`（由脚本生成，带 `revision_log`）
- Test: `tests/research/test_prereg.py`

**Interfaces:**
- Produces: `build_prereg(conn, freeze_date: str) -> dict`：含 `windows`（由 bars 实际日期算出 10 个窗口的 train_start/train_end/test_start/test_end）、`arms`、`warmup=253`、`train=1000`、`test=250`、`stride=250`、`bootstrap={block_mean:20, n:10000, seed:20261213}`、`gate={mean_lt_zero:True, ci95_upper_lt_zero:True, window_win_rate>=0.60}`、`price_basis`、`calendar_years`（逐年 status）。
- Produces: `canonical_sha256(prereg: dict) -> str`（`json.dumps(sort_keys=True, separators=(',',':'))`）

- [ ] **Step 1: 写失败测试**

```python
def test_windows_are_disjoint_and_cover_tail(tmp_path):
    conn = _seeded_db(tmp_path)             # 3,772 根合成 bar，日期用 nyse_hist 会话
    p = build_prereg(conn, "2026-12-13")
    ws = p["windows"]
    assert len(ws) == 10
    for a, b in zip(ws, ws[1:]):
        assert a["test_end"] < b["test_start"]
        assert a["test_end"] == a["train_end"]   # 测试窗紧接训练窗
    assert ws[-1]["test_end"] <= "2026-12-11"

def test_prereg_is_stable_hash():
    p = build_prereg(conn, "2026-12-13")
    assert canonical_sha256(p) == canonical_sha256(dict(p))

def test_prereg_rejects_short_history(tmp_path):
    conn = _seeded_db(tmp_path, n=1200)
    with pytest.raises(SystemExit, match="insufficient history"):
        build_prereg(conn, "2026-12-13")
```

- [ ] **Step 2: 跑测试确认失败**

- [ ] **Step 3: 实现**

窗口由**日历会话**（不是库内 bar）枚举，避免缺 bar 导致错位。`calendar_year_status` 里 `MISSING_OFFICIAL` 的年份列入 `prereg["calendar_years"]`，运行器据此判定 `INSUFFICIENT_EVIDENCE`。

- [ ] **Step 4: 跑测试** → 3 passed；然后真实生成并打印 sha256

Run: `python3 tools/write_prereg.py` → 打印 `prereg sha256=<hex> windows=10`

- [ ] **Step 5: 提交**

```bash
git add tools/write_prereg.py docs/research/volatility-walkforward-prereg-2026-12-13.json tests/research/test_prereg.py
git commit -m "feat(research): preregistered walk-forward windows, grid, bootstrap and gate"
```

---

### Task 7: walk-forward 运行器

**Review:** per-task — look-ahead correctness

**Files:**
- Create: `tools/run_walkforward.py`
- Test: `tests/research/test_walkforward.py`

**Interfaces:**
- Consumes: `scales.*`, `prereg` JSON, `research.db`
- Produces: `run(conn, prereg: dict, run_id: str) -> dict`：逐窗口逐日写 `walkforward_pred`（4 臂）、逐窗口写 `walkforward_fit`（M2/M3）
- Produces: `summarize(conn, run_id, prereg) -> dict`（各臂测试期 QLIKE 均值、逐窗口差值、分年差值）

- [ ] **Step 1: 写失败测试（前视泄漏 + 回退规则）**

```python
def test_future_prices_do_not_change_past_predictions():
    conn = _seeded_db(tmp_path)
    run_a = run(conn, PREREG, "runA")
    _shuffle_prices_after(conn, "2024-01-01", factor=3.0)
    conn2 = _reopen(tmp_path)
    run_b = run(conn2, PREREG, "runB")
    rows = lambda r: conn2.execute(
        "SELECT arm,target_date,sigma FROM walkforward_pred WHERE run_id=? AND target_date<'2024-01-01'"
        " ORDER BY arm,target_date", (r,)).fetchall()
    assert rows(run_a["run_id"]) == rows(run_b["run_id"])

def test_nonconverged_fit_falls_back_to_m0(tmp_path, monkeypatch):
    monkeypatch.setattr(scales, "fit_garch", lambda *a, **k: scales.FitResult({}, False, 0, float("nan"), "forced"))
    res = run(conn, PREREG, "runC")
    fit = conn.execute("SELECT converged FROM walkforward_fit WHERE run_id='runC' AND arm='M2'").fetchall()
    assert all(c == 0 for (c,) in fit)
    d = conn.execute("SELECT COUNT(*) FROM walkforward_pred p JOIN walkforward_pred q"
                     " ON p.target_date=q.target_date WHERE p.run_id='runC' AND q.run_id='runC'"
                     " AND p.arm='M2' AND q.arm='M0' AND p.sigma=q.sigma").fetchone()[0]
    assert d > 0
```

- [ ] **Step 2: 跑测试确认失败**

- [ ] **Step 3: 实现**

每日：$T$、$E(T)$ 从日历取；$Y_T$ 只有结算时刻可用，但**估计器只用 `bars_raw` 中 `< T` 的行**。测试窗内的每日预测即使 $T$ 的 bar 已入库也必须只用过去——用显式切片 `rows[:i]` 实现，禁止 numpy 全序列滚动后取窗口（那是常见泄漏源）。

- [ ] **Step 4: 跑测试 + 真实运行**

Run: `pytest tests/research/test_walkforward.py -v` → 2 passed
Run: `python3 tools/run_walkforward.py --run-id r20261213` → 打印各臂 QLIKE 均值；总耗时 < 10 min

- [ ] **Step 5: 提交**

```bash
git add tools/run_walkforward.py tests/research/test_walkforward.py
git commit -m "feat(research): walk-forward runner with look-ahead and fallback tests"
```

---

### Task 8: 判决与独立复算门

**Files:**
- Create: `src/research/verdict.py`
- Create: `tools/verify_vol_research.py`
- Modify: `tools/run_walkforward.py`（末尾调 `decide()` 并写 `verdict`）
- Test: `tests/research/test_verdict.py`

**Interfaces:**
- Produces: `block_bootstrap_ci(d: np.ndarray, block_mean=20, n=10000, seed=20261213) -> tuple[float, float]`（stationary bootstrap）
- Produces: `decide(conn, run_id, prereg, track="SCALE") -> dict(verdict, top_arm, primary_diff, ci_lo, ci_hi, eras_json)`；`track="DIRECTION"` 时主指标换成 Brier 差、比较对象是 `BASE` 臂
- Produces: `tools/verify_vol_research.py`：只读 `research.db`，从 `walkforward_pred` 重算 QLIKE 均值与 CI，与 `verdict` 行比对；任何不一致 exit 1

- [ ] **Step 1: 写失败测试**

```python
def test_bootstrap_ci_is_deterministic():
    d = np.random.default_rng(1).normal(0.05, 1.0, 500)
    assert block_bootstrap_ci(d) == block_bootstrap_ci(d)

def test_decide_no_gain_when_worse():
    conn = _db_with_diffs(tmp_path, m2_minus_m0=+0.01)
    r = decide(conn, "runX", PREREG)
    assert r["verdict"] == "NO_GAIN"

def test_decide_gain_and_top1_only():
    conn = _db_with_diffs(tmp_path, m2_minus_m0=-0.02, m3_minus_m0=+0.01)
    r = decide(conn, "runX", PREREG)
    assert r["top_arm"] == "M2" and r["verdict"] == "GAIN"

def test_insufficient_when_unevidenced_years_dominate():
    conn = _db_with_diffs(tmp_path, m2_minus_m0=-0.02, missing_years_frac=0.30)
    assert decide(conn, "runX", PREREG)["verdict"] == "INSUFFICIENT_EVIDENCE"

def test_direction_decide_compares_to_base():
    conn = _db_with_direction(tmp_path, lr8_minus_base=-0.002)
    r = decide(conn, "dX", PREREG, track="DIRECTION")
    assert r["top_arm"] == "LR8" and r["verdict"] == "GAIN"

def test_verifier_detects_tampered_verdict(tmp_path):
    conn = _db_with_diffs(tmp_path, m2_minus_m0=-0.02)
    decide(conn, "runX", PREREG)
    conn.execute("UPDATE verdict SET primary_diff=0.99 WHERE track='SCALE' AND run_id='runX'")   # 触发器会拒
```

> 注：第 5 个测试改为断言 UPDATE 抛 `sqlite3.IntegrityError`，并另写一个测试：手工 `INSERT` 一条与重算不符的 verdict（用独立 conn + `DROP TRIGGER` 的副本库），验证 `verify_vol_research.py` 返回非 0。

- [ ] **Step 2: 跑测试确认失败**

- [ ] **Step 3: 实现**

`decide` 的排序键为全测试期 QLIKE 均值，并列按臂名。`eras_json` 记录每个测试窗与每个自然年的 $\bar d$。

- [ ] **Step 4: 跑测试与真实判决**

Run: `pytest tests/research/test_verdict.py -v` → passed
Run: `python3 tools/verify_vol_research.py --run-id r20261213` → exit 0 且打印 `OK: verdict reproduced`

- [ ] **Step 5: 提交**

```bash
git add src/research/verdict.py tools/verify_vol_research.py tools/run_walkforward.py tests/research/test_verdict.py
git commit -m "feat(research): top-1 verdict, stationary bootstrap CI, independent recompute gate"
```

---

### Task 7b: 方向轨特征与逻辑回归

**Review:** per-task — look-ahead in feature construction

**Files:**
- Create: `src/research/direction.py`
- Test: `tests/research/test_direction.py`

**Interfaces:**
- Consumes: `bars_raw` 的 `c` 序列（升序、无缺口）
- Produces: `features(closes: np.ndarray, i: int) -> np.ndarray`（长度恒为 8，顺序照抄 spec §4.5b；只用下标 `< i` 的收盘）
- Produces: `fit_logit(X: np.ndarray, y: np.ndarray, lam: float = 1.0) -> dict(w: np.ndarray, b: float, converged: bool, n_iter: int)`（截距不罚；Newton/IRLS，最多 100 次）
- Produces: `predict(fit: dict, X: np.ndarray) -> np.ndarray`
- Produces: `history_up_rate(closes, i, window: int = 250) -> float`（用 `< i` 的日收益；不足 250 时扩张窗口，至少 20 个；不足 20 返回 `None`）

- [ ] **Step 1: 写失败测试**

```python
def test_features_use_only_past():
    c = np.r_[np.linspace(100, 200, 300), np.full(50, 999.0)]   # 未来价格被污染
    assert np.allclose(features(c, 300), features(c, 300))       # 与自身一致
    c2 = c.copy(); c2[300:] = 1.0
    assert np.allclose(features(c, 300), features(c2, 300))      # 未来不影响过去

def test_features_length_and_finiteness():
    f = features(np.linspace(100, 200, 400), 300)
    assert f.shape == (8,) and np.all(np.isfinite(f))

def test_logit_recovers_separable_signal():
    rng = np.random.default_rng(3)
    X = rng.normal(size=(4000, 8))
    y = (X[:, 0] + 0.5 * rng.normal(size=4000) > 0).astype(float)
    fit = fit_logit(X, y)
    assert fit["converged"] and fit["w"][0] > 0.5

def test_history_up_rate_warmup():
    assert history_up_rate(np.linspace(1, 2, 30), 10) is None      # <20 个收益
    assert 0.0 <= history_up_rate(np.linspace(1, 2, 300), 250) <= 1.0
```

- [ ] **Step 2: 跑测试确认失败** → `ImportError`

- [ ] **Step 3: 实现 `src/research/direction.py`**

`features` 内部先 `r = np.diff(np.log(closes[:i]))`，再按 spec 定义取各窗口；**禁止**对全序列做 `np.diff` 后切片（会引入未来）。`fit_logit` 目标 $	frac12\|w\|^2\lambda + \sum \log(1+e^{-y_i x_i\cdot w})$ 用 IRLS，`y ∈ {0,1}`。

- [ ] **Step 4: 跑测试** → 4 passed

- [ ] **Step 5: 提交**

```bash
git add src/research/direction.py tests/research/test_direction.py
git commit -m "feat(research): direction features and L2 logistic fit (past-only, 8 features)"
```

---

### Task 7c: 方向轨 walk-forward

**Review:** per-task — look-ahead correctness

**Files:**
- Modify: `tools/run_walkforward.py`（新增 `--track DIRECTION`）
- Test: `tests/research/test_walkforward_direction.py`

**Interfaces:**
- Consumes: `direction.*`, `verdict.block_bootstrap_ci`, 同一 `prereg["windows"]`
- Produces: `run_direction(conn, prereg, run_id) -> dict`：逐日写 `walkforward_pred(track='DIRECTION')` 两臂 —— `BASE`（滚动历史上涨比例，`sigma/qlike` 为 NULL）与 `LR8`（逻辑回归，`p_up/brier` 有值）；逐窗口写 `walkforward_fit(track='DIRECTION', arm='LR8')`。

- [ ] **Step 1: 写失败测试**

```python
def test_future_prices_do_not_change_direction_predictions():
    conn = _seeded_db(tmp_path)
    run_direction(conn, PREREG, "dA")
    _shuffle_prices_after(conn, "2024-01-01", factor=3.0)
    conn2 = _reopen(tmp_path)
    run_direction(conn2, PREREG, "dB")
    rows = lambda r: conn2.execute(
        "SELECT arm,target_date,p_up FROM walkforward_pred WHERE track='DIRECTION'"
        " AND run_id=? AND target_date<'2024-01-01' ORDER BY arm,target_date", (r,)).fetchall()
    assert rows("dA") == rows("dB")

def test_base_predicts_rolling_up_rate_not_half():
    conn = _seeded_db(tmp_path, drift=+0.0010)      # 构造明显上涨序列
    run_direction(conn, PREREG, "dC")
    p = [r[0] for r in conn.execute(
        "SELECT p_up FROM walkforward_pred WHERE track='DIRECTION' AND arm='BASE' "
        "AND run_id='dC' AND in_test_window=1")]
    assert len(p) > 0 and min(p) > 0.5             # 不是 0.5，也不是 0.5 常数

def test_only_two_arms_written():
    arms = {r[0] for r in conn.execute(
        "SELECT DISTINCT arm FROM walkforward_pred WHERE track='DIRECTION'")}
    assert arms == {"BASE", "LR8"}
```

- [ ] **Step 2: 跑测试确认失败**

- [ ] **Step 3: 实现**

`BASE` 与 `LR8` 都用 `features`/`history_up_rate` 的过去切片；`LR8` 标准化统计量只取训练窗。收敛失败（`converged=False`）→ 该窗口 `LR8` 回退 `BASE` 并记录，与尺度轨同规则。

- [ ] **Step 4: 跑测试 + 真实运行**

Run: `pytest tests/research/test_walkforward_direction.py -v` → 3 passed
Run: `python3 tools/run_walkforward.py --track DIRECTION --run-id d20261213` → 打印两臂 Brier

- [ ] **Step 5: 提交**

```bash
git add tools/run_walkforward.py tests/research/test_walkforward_direction.py
git commit -m "feat(research): direction walk-forward (rolling up-rate baseline vs LR8)"
```

---

### Task 9: 研究 README 与生产库隔离断言

**Files:**
- Create: `docs/research/spy-history/README.md`
- Test: `tests/research/test_isolation.py`

**Interfaces:**
- Produces: 文档记录 payload sha256、bars 数、窗口表、**尺度轨与方向轨各自的参数与 verdict**、日历证据等级（含 `SANDY_TIER_B` / `BUSH_TIER_A`）、限制声明（无 2008、分红入收益、2011–2013 取证结果）。

- [ ] **Step 1: 写失败测试**

```python
def test_ledger_source_untouched():
    import ledger.ledger as L, ledger.calendar as C
    assert not hasattr(L, "research")
    assert not hasattr(C, "research")

def test_research_db_does_not_reference_ledger_tables(tmp_path):
    conn = open_research(tmp_path / "r.db")
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert not ({"forecast_ledger", "daily_observation"} & names)
```

- [ ] **Step 2: 跑测试确认失败**

- [ ] **Step 3: 写 README**（数据与结果照实填）

- [ ] **Step 4: 跑测试 → 2 passed；全量 `pytest tests/` → 全绿**

- [ ] **Step 5: 提交**

```bash
git add docs/research/spy-history/README.md tests/research/test_isolation.py
git commit -m "docs(research): SPY history provenance and research/production isolation"
```

---

## Self-Review

- **Spec coverage**：§3.1 价格口径→T2；§3.2 研究库→T1；§3.3 日历取证→T3/T4；§4.1 损失→T8；§4.2 四臂→T5；§4.3 GARCH 规范与正控→T5；§4.4 窗口→T6；§4.5 统计门→T8；§4.6 盲期→文档（T9 README），不实现代码（盲期数据尚不存在）。§5 可复算→T6/T8/T9。
- **Review marks**：T1（persisted format）、T5（数值优化承载）、T7（前视）、T7b（特征前视）、T7c（前视）已标。
- **类型一致性**：`FitResult` 字段 `params/converged/n_iter/ll/message` 在 T5 定义、T7 消费；`open_research` 签名 T1 定义、T2–T9 消费。
- **比例**：11 个任务，每个 1–4 个测试 + 实现 + 提交。
- **两轨隔离**：尺度轨与方向轨不共享任何损失函数与判决代码（只共享窗口数组与 bootstrap 工具）；`verdict` 以 `(track, run_id)` 为键，互不覆盖。
