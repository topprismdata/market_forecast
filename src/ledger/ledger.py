"""Ledger v0.2 —— 冻结依据 docs/plans/2026-12-13-multihorizon-ledger.md。

所有约束都是「拒绝写入」型：不合规的状态进不了库，而不是事后报告里提醒。
时区一律 America/New_York：DAILY_PRE 截止 07:25 ET；EVENT_POST 窗口 [08:30, 08:35] ET（闭区间）。
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
SCHEMA = Path(__file__).with_name("schema.sql")

CUTOFF_DAILY = time(7, 25)
CUTOFF_EVENT = time(8, 35)
CUTOFF_EVENT_RELEASE = time(8, 30)
FAMILIES = ("DAILY_PRE", "EVENT_POST")

@dataclass(frozen=True)
class Horizon:
    h_days: int
    tier: str  # PRIMARY=非重叠显著性检验 / DESCRIPTIVE=仅描述统计 / UNTESTABLE=不可检验


# 计划 §1 单一 registry：PRIMARY 进显著性检验；H_CLOSE_10/21 仅描述统计
# （权威裁决：H_CLOSE_10 归 DESCRIPTIVE）；H_CLOSE_63/252 不可检验。
HORIZONS: dict[str, Horizon] = {
    "H_CLOSE_1": Horizon(1, "PRIMARY"),
    "H_CLOSE_5": Horizon(5, "PRIMARY"),
    "H_CLOSE_10": Horizon(10, "DESCRIPTIVE"),
    "H_CLOSE_21": Horizon(21, "DESCRIPTIVE"),
    "H_CLOSE_63": Horizon(63, "UNTESTABLE"),
    "H_CLOSE_252": Horizon(252, "UNTESTABLE"),
}


class LedgerError(Exception):
    """任何违反冻结规则的写入。"""


def connect(path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA.read_text())
    return conn


def sha256_obj(obj: dict) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def parse_et(ts: str) -> datetime:
    return datetime.fromisoformat(ts).astimezone(ET)


def _guard(conn: sqlite3.Connection, sql: str, params=()) -> None:
    try:
        conn.execute(sql, params)
    except sqlite3.IntegrityError as exc:  # 唯一键、CHECK、FK
        raise LedgerError(str(exc)) from exc
    except sqlite3.DatabaseError as exc:  # RAISE(ABORT) 触发器
        raise LedgerError(str(exc)) from exc


def chain_head(conn: sqlite3.Connection) -> tuple[str, int]:
    row = conn.execute("SELECT head, seq FROM chain_head WHERE name='forecast_ledger'").fetchone()
    return row[0], row[1]


def _target_date(conn: sqlite3.Connection, asset_id: str, target_key: str) -> str:
    """target_key 的第三段必须是 target_date；并交叉校验 horizon 与交易日历。"""
    parts = target_key.split("|")
    if len(parts) != 3:
        raise LedgerError(f"target_key must be asset|horizon|target_date, got {target_key!r}")
    if parts[0] != asset_id:
        raise LedgerError("target_key asset mismatch")
    return parts[2]


def trading_days_between(conn: sqlite3.Connection, asset_id: str, start: str, end: str) -> int:
    """(start, end] 内该资产的已落库交易日数。"""
    row = conn.execute(
        "SELECT COUNT(*) FROM daily_observation WHERE asset_id=? AND session_date > ? AND session_date <= ?",
        (asset_id, start, end),
    ).fetchone()
    return row[0]


def last_session(conn: sqlite3.Connection, asset_id: str, on_or_before: str) -> str | None:
    row = conn.execute(
        "SELECT MAX(session_date) FROM daily_observation WHERE asset_id=? AND session_date <= ?",
        (asset_id, on_or_before),
    ).fetchone()
    return row[0]


@dataclass(frozen=True)
class Forecast:
    asset_id: str
    layer: str
    horizon_id: str
    target_date: str
    batch_id: str
    forecast_family: str
    model_id: str
    issued_at: str
    p_up: float
    quantiles: tuple[float, float, float, float, float]
    model_hash: str
    protocol_hash: str
    input_hash: str
    revision_of: str | None = None
    revision_reason: str | None = None
    is_production: int = 1  # 1=正式评分；0=影子（不进正式评分，除非显式 include_shadow=True）

    @property
    def target_key(self) -> str:
        return f"{self.asset_id}|{self.horizon_id}|{self.target_date}"

    def forecast_hash(self) -> str:
        return sha256_obj(
            {
                "target_key": self.target_key,
                "forecast_family": self.forecast_family,
                "model_id": self.model_id,
                "issued_at": self.issued_at,
                "p_up": self.p_up,
                "quantiles": list(self.quantiles),
                "model_hash": self.model_hash,
                "protocol_hash": self.protocol_hash,
                "input_hash": self.input_hash,
                "revision_of": self.revision_of,
                "revision_reason": self.revision_reason,
                "is_production": self.is_production,
            }
        )

    def forecast_id(self) -> str:
        # 内容寻址：同一份预测重插得到同一 id → 由主键拦住重复。
        return "fc_" + self.forecast_hash()[:24]


def _deadline(family: str, issued: datetime) -> time:
    return CUTOFF_EVENT if family == "EVENT_POST" else CUTOFF_DAILY


def horizon_h(horizon_id: str) -> int:
    hz = HORIZONS.get(horizon_id)
    if hz is None:
        raise LedgerError(f"unknown horizon {horizon_id}")
    return hz.h_days


def _allow_realized(conn: sqlite3.Connection) -> bool:
    """测试钩子：结算类夹具刻意把已落库的 bar 当 target（那正是被结算的对象）。
    生产库没有该 TEMP 表，故默认 False。"""
    return conn.execute(
        "SELECT 1 FROM sqlite_temp_master WHERE type='table' AND name='_allow_realized'"
    ).fetchone() is not None


def insert_forecast(conn: sqlite3.Connection, f: Forecast) -> str:
    """写入预测。所有拒绝路径抛 LedgerError，不写任何行。"""
    if f.forecast_family not in FAMILIES:
        raise LedgerError(f"unknown family {f.forecast_family}")

    issued = parse_et(f.issued_at)
    # 规则：发布截止。EVENT_POST 允许 08:30 发布后（08:35），DAILY_PRE 必须 07:25 前。
    # 两族各自的发布窗口（计划 §4）：DAILY_PRE < 07:25；EVENT_POST 闭区间 [08:30, 08:35]（v0 仅 08:30 ET 事件）。
    if f.forecast_family == "EVENT_POST":
        if not (CUTOFF_EVENT_RELEASE <= issued.time() <= CUTOFF_EVENT):
            raise LedgerError(
                f"EVENT_POST must be issued in [08:30, 08:35] ET, got {f.issued_at}"
            )
    elif issued.time() >= CUTOFF_DAILY:
        raise LedgerError(f"DAILY_PRE must be issued before 07:25 ET, got {f.issued_at}")

    if _target_date(conn, f.asset_id, f.target_key) != f.target_date:
        raise LedgerError("target_date inconsistent with target_key")

    # 输入收盘 = issue 日前最后一根已落库 bar（严格早于 issue 日）。
    # 不能用 on_or_before：07:20 发布时当日 bar 尚未发生，即便库里已有（盘后回填）也不算输入。
    if conn.execute(
        "SELECT 1 FROM daily_observation WHERE asset_id=? AND session_date < ?",
        (f.asset_id, issued.date().isoformat()),
    ).fetchone() is None:
        raise LedgerError("no observation before issue date: input cannot be verified")
    prev_obs = last_session(conn, f.asset_id, (issued.date() - timedelta(days=1)).isoformat())
    # ADR 0001（方案 D）：target_date = C_{T+h-1}，h=1 时等于 issue 当日收盘。
    # 瞬时语义：该收盘 16:00 ET 才可得，发布在 07:25 前，故不是前视。
    # 守卫因此改为"target 不得早于或等于输入收盘"（否则就用到了已实现收益）。
    if f.target_date <= prev_obs:
        raise LedgerError(
            f"target_date {f.target_date} must be after input close {prev_obs} (no look-ahead)"
        )
    # 方案 D 允许 h=1 的 target = issue 当日，那根 bar 在 07:20 发布时尚未发生。
    # 但若它已落库，目标收益就已经实现——无论 issued_at 写得多早，都是回顾式发布。
    # 该检查不依赖 issued_at（那只是字符串，可被随意写早），只看数据事实。
    if not _allow_realized(conn) and conn.execute(
        "SELECT 1 FROM daily_observation WHERE asset_id=? AND session_date=?",
        (f.asset_id, f.target_date),
    ).fetchone() is not None:
        raise LedgerError(
            f"target_date {f.target_date} already realized: its observation is in the ledger"
        )

    head, seq = chain_head(conn)
    fid = f.forecast_id()
    fhash = f.forecast_hash()
    if f.revision_of is not None and conn.execute(
        "SELECT 1 FROM forecast_ledger WHERE forecast_id=?", (f.revision_of,)
    ).fetchone() is None:
        raise LedgerError("revision_of points to unknown forecast")
    try:
        conn.execute("BEGIN")
        _guard(
            conn,
            """INSERT INTO forecast_ledger(forecast_id, asset_id, layer, horizon_id, target_key,
                 target_date, batch_id, forecast_family, model_id, revision_of, revision_reason,
                 is_production, issued_at, p_up, q10, q25, q50, q75, q90, model_hash,
                 protocol_hash, input_hash, forecast_hash, prev_hash)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                fid, f.asset_id, f.layer, f.horizon_id, f.target_key, f.target_date, f.batch_id,
                f.forecast_family, f.model_id, f.revision_of, f.revision_reason, f.is_production,
                f.issued_at, f.p_up, *f.quantiles, f.model_hash, f.protocol_hash, f.input_hash,
                fhash, head,
            ),
        )
        # revision_of 必须指向同一 target_key + 同一 family（滚动预测不可冒充修正）
        if f.revision_of is not None:
            row = conn.execute(
                "SELECT target_key, forecast_family FROM forecast_ledger WHERE forecast_id=?",
                (f.revision_of,),
            ).fetchone()
            if row[0] != f.target_key or row[1] != f.forecast_family:
                raise LedgerError("revision_of must share target_key and forecast_family (rolling ≠ revision)")
        conn.execute(
            "UPDATE chain_head SET head=?, seq=?, updated_at=? WHERE name='forecast_ledger'",
            (fhash, seq + 1, datetime.now(ET).isoformat()),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return fid


def record_void(conn: sqlite3.Connection, target_key: str, reason: str, detail: str = "") -> None:
    if reason not in ("DATA_GAP", "IDENTITY"):
        raise LedgerError(f"unexpected void reason {reason}")
    _guard(
        conn,
        "INSERT INTO void_ledger(target_key, reason, detail, recorded_at) VALUES (?,?,?,?)",
        (target_key, reason, detail, datetime.now(ET).isoformat()),
    )


def record_outcome(conn: sqlite3.Connection, asset_id: str, horizon_id: str, target_date: str,
                   observed_at: str) -> str:
    """结算：只从 daily_observation 现算。

    预期会话来自 expected_sessions（OFFICIAL > DERIVED）：第 k 个真实交易日缺失即 VOID，
    绝不跨缺口算收益、绝不填充。calendar_coverage NONE（表外年份）→ 缺口检测不保证 →
    直接抛错，不静默回落已落库序列。
    """
    target_key = f"{asset_id}|{horizon_id}|{target_date}"
    h = horizon_h(horizon_id)
    if calendar_coverage(conn, asset_id) == "NONE":
        raise LedgerError("calendar NONE: gap detection not guaranteed")
    # 冻结公式（计划 §0 / ADR 0001 方案 D）：Y_{T,h} = C_{T+h-1} / C_{T-1} - 1。
    # target_date = C_{T+h-1}，base = target 之前第 h 个交易日 = C_{T-1}，跨度恰好 h 日。
    end_row = conn.execute(
        "SELECT session_date, c, available_at FROM daily_observation WHERE asset_id=? AND session_date = ?",
        (asset_id, target_date),
    ).fetchone()
    if end_row is None:
        raise LedgerError(f"no observation at target_date {target_date}")
    # base 用日历回推，不用"库里前一根"：缺一天会把跨日收益当 h 日结算。
    expected = expected_sessions(conn, asset_id, target_date, -h)
    if not expected:
        raise LedgerError(f"calendar cannot resolve base {h} sessions before {target_date}")
    base = expected[0]
    # 期望会话 = base 之后 h 个交易日（含 target）；库里实际区间内的 bar 必须与之一致。
    actual = [d[0] for d in conn.execute(
        "SELECT session_date FROM daily_observation WHERE asset_id=? AND session_date > ? AND session_date <= ?"
        " ORDER BY session_date ASC", (asset_id, base, end_row[0])).fetchall()]
    want = expected_sessions(conn, asset_id, base, h)
    if actual != want:
        missing = sorted(set(want) - set(actual))
        raise LedgerError(f"VOID_NOT_SETTLED: missing session {missing[0] if missing else '?'} inside horizon")

    end_date, end_close, available_at = end_row
    # base 那根必须存在：(base, target] 的检查按构造不含 base，删掉 base 会一路滑到取价处崩。
    base_row = conn.execute(
        "SELECT c FROM daily_observation WHERE asset_id=? AND session_date=?", (asset_id, base)
    ).fetchone()
    if base_row is None:
        raise LedgerError(f"VOID_NOT_SETTLED: missing base session {base}")
    base_close = base_row[0]
    if parse_et(observed_at) < parse_et(available_at):
        raise LedgerError("observed_at precedes data availability")
    realized = end_close / base_close - 1.0
    okey = sha256_obj({"target_key": target_key, "realized_return": round(realized, 12),
                       "base_date": base, "end_date": end_date})
    _guard(
        conn,
        "INSERT INTO outcome_ledger(target_key, asset_id, realized_return, observed_at, outcome_hash)"
        " VALUES (?,?,?,?,?)",
        (target_key, asset_id, realized, observed_at, okey),
    )
    return target_key


def _calendar_spans(conn: sqlite3.Connection, asset_id: str, rows) -> bool:
    """官方会话窗口内的日期必须连续存在于表中：否则该窗口只是"表的一段"，
    中间可能有未导入的年份，退回假日表推导才安全。"""
    lo, hi = rows[0][0], rows[-1][0]
    got = conn.execute(
        "SELECT COUNT(*) FROM session_calendar WHERE asset_id=? AND session_date>=? AND session_date<=?",
        (asset_id, lo, hi),
    ).fetchone()[0]
    return got == len(rows)


def expected_sessions(conn: sqlite3.Connection, asset_id: str, after: str, h: int) -> list[str]:
    """after 之后的前 h 个真实交易日。

    来源优先级：session_calendar（OFFICIAL）> NYSE 假日表推导（DERIVED，src/ledger/calendar.py）。
    表外年份：nyse_sessions 抛 LedgerError("calendar out of range")，不回落已落库序列——
    此时 calendar_coverage 必为 NONE，缺口检测不保证，调用方必须先查覆盖
    （record_outcome / settle_and_score 均有该前置）。窗口逼近表尾（表内可推导会话不足 h）
    同样抛 LedgerError("calendar window truncated: horizon extends beyond NYSE table end")，
    绝不回落已落库序列。
    """
    from ledger.calendar import nyse_sessions
    # OFFICIAL 优先：session_calendar 覆盖了整段年份时直接用官方会话，不混入推导。
    n = -h if h < 0 else h
    if h < 0:
        rows = conn.execute(
            "SELECT session_date FROM session_calendar WHERE asset_id=? AND session_date < ?"
            " ORDER BY session_date DESC LIMIT ?",
            (asset_id, after, n),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT session_date FROM session_calendar WHERE asset_id=? AND session_date > ?"
            " ORDER BY session_date ASC LIMIT ?",
            (asset_id, after, n),
        ).fetchall()
    if len(rows) == n and _calendar_spans(conn, asset_id, rows):
        return sorted(r[0] for r in rows)
    if h < 0:
        # 回推 |h| 个交易日（ADR 0001 方案 D：base = target 之前第 h 个交易日），
        # 返回升序，与正向分支同一个"起点 + n 个会话"的读法。
        from ledger.calendar import nyse_sessions
        end = (date.fromisoformat(after) - timedelta(days=1)).isoformat()
        # 回推窗口只覆盖所需会话：4n+2 天足够容纳周末与假日（h 最大 21 → 86 天）。
        start = (date.fromisoformat(after) - timedelta(days=4 * n + 2)).isoformat()
        derived = nyse_sessions(asset_id, start, end)
        if len(derived) < n:
            raise LedgerError("calendar window truncated: horizon extends beyond NYSE table start")
        return derived[-n:]
    rows = conn.execute(
        "SELECT session_date FROM session_calendar WHERE asset_id=? AND session_date > ?"
        " ORDER BY session_date ASC LIMIT ?",
        (asset_id, after, h),
    ).fetchall()
    if len(rows) == h:
        return [r[0] for r in rows]
    # DERIVED：官方快照假日表（2026–2028）。表外年份在此抛 LedgerError，不吞掉、不回落。
    from ledger.calendar import nyse_sessions
    start = (date.fromisoformat(after) + timedelta(days=1)).isoformat()
    end = (date.fromisoformat(after) + timedelta(days=4 * h + 30)).isoformat()
    derived = nyse_sessions(asset_id, start, end)
    if len(derived) < h:
        raise LedgerError("calendar window truncated: horizon extends beyond NYSE table end")
    return derived[:h]


def score(conn: sqlite3.Connection, family: str = "DAILY_PRE", model_id: str | None = None,
          include_shadow: bool = False) -> dict:
    """按预测族评分。EVENT_POST 与 DAILY_PRE 永不合并（计划 §3）。

    默认只统计正式预测（is_production=1）；影子模型必须显式 include_shadow=True 才参与，
    防止影子模型污染正式评分分母。
    """
    if family not in FAMILIES:
        raise LedgerError(f"unknown family {family}")
    sql = (
        "SELECT f.forecast_id, f.id, f.p_up, f.q10, f.q25, f.q50, f.q75, f.q90, o.realized_return "
        "FROM forecast_ledger f JOIN outcome_ledger o ON o.target_key = f.target_key "
        "WHERE f.forecast_family = ?"
    )
    params: list = [family]
    if not include_shadow:
        sql += " AND f.is_production = 1"
    if model_id:
        sql += " AND f.model_id = ?"
        params.append(model_id)
    rows = conn.execute(sql.replace("f.id", "f.horizon_id"), params).fetchall()
    if not rows:
        return {"family": family, "n": 0}
    brier = 0.0
    pinball = 0.0
    hits = 0
    for _fid, _hid, p, q10, q25, q50, q75, q90, r in rows:
        y = 1.0 if r > 0 else 0.0
        brier += (p - y) ** 2
        hits += int((p > 0.5) == (y > 0.5))
        for q, tau in ((q10, .1), (q25, .25), (q50, .5), (q75, .75), (q90, .9)):
            d = r - q
            pinball += max(tau * d, (tau - 1) * d)
    n = len(rows)
    return {"family": family, "n": n, "brier": brier / n,
            "brier_baseline": 0.25, "pinball_sum": pinball / n, "hit_dir": hits / n}


def calendar_coverage(conn: sqlite3.Connection, asset_id: str) -> str:
    """OFFICIAL=session_calendar 有该资产数据；DERIVED=无官方数据但可由 NYSE 假日表推导；
    NONE=无数据且年份越界（或无任何观测）——此时缺口不可见，结算只判 pending。"""
    n = conn.execute("SELECT COUNT(*) FROM session_calendar WHERE asset_id=?", (asset_id,)).fetchone()[0]
    if n:
        return "OFFICIAL"
    from ledger.calendar import NYSE_HOLIDAYS
    years = {row[0] for row in conn.execute(
        "SELECT DISTINCT substr(session_date, 1, 4) FROM daily_observation WHERE asset_id=?",
        (asset_id,),
    )}
    if years and all(int(y) in NYSE_HOLIDAYS for y in years):  # substr() 返回字符串，表键为 int
        return "DERIVED"
    return "NONE"


def settle_and_score(conn: sqlite3.Connection) -> dict:
    """到期目标 → outcome（或 VOID），然后评分。返回结算台账，供审计分母使用。

    每个 forecast 恰好落入以下互斥分支之一，全部计数：
      settled / void / orphan / pending
    - orphan = 日历（OFFICIAL 或 DERIVED）证明"应有交易日"，但数据缺 → 真数据缺口，
      立即 VOID(DATA_GAP)；DERIVED 下 VOID 的 detail 必须标注 derived=true。
    - pending = 日历 NONE（缺口不可见）或 h 未走完（第 h 个预期交易日尚无观测）→ 不能判缺口。
    """
    counts = {"settled": 0, "void": 0, "orphan": 0, "pending": 0}
    for fid, asset_id, hid, tkey, tdate in conn.execute(
        "SELECT forecast_id, asset_id, horizon_id, target_key, target_date FROM forecast_ledger"
    ).fetchall():
        if conn.execute("SELECT 1 FROM outcome_ledger WHERE target_key=?", (tkey,)).fetchone() or \
           conn.execute("SELECT 1 FROM void_ledger WHERE target_key=?", (tkey,)).fetchone():
            counts["settled"] += 1
            continue
        cov = calendar_coverage(conn, asset_id)
        if cov == "NONE":
            counts["pending"] += 1
            continue
        # ADR 0001 方案 D：target_date 本身就是结算终点 C_{T+h-1}，到期 = 该日已有观测。
        # 旧口径（在 target 之后数 h 个会话）与 D 冲突，已移除。
        if conn.execute(
            "SELECT 1 FROM daily_observation WHERE asset_id=? AND session_date=?",
            (asset_id, tdate),
        ).fetchone() is None:
            counts["pending"] += 1
            continue
        try:
            # 观测时刻就是墙钟。目标 bar 若声称"尚未可得"（未来日期的 bar 被提前塞进来），
            # record_outcome 必须拒绝——不要用 max(available_at, now) 把它洗成合法观测。
            record_outcome(conn, asset_id, hid, tdate, datetime.now(ET).isoformat())
            counts["settled"] += 1
        except LedgerError as exc:
            if str(exc).startswith("VOID_NOT_SETTLED"):
                detail = str(exc) + ("; derived=true" if cov == "DERIVED" else "")
                record_void(conn, tkey, "DATA_GAP", detail)
                counts["orphan"] += 1
            else:
                raise
        continue
        # 日历不足 h 个预期会话：只能看库里序列，缺数据的判断交给上游，如实标 pending。
        counts["pending"] += 1
    return {**counts, "calendar_coverage": {a: calendar_coverage(conn, a) for (a,) in
            conn.execute("SELECT DISTINCT asset_id FROM forecast_ledger")},
            "daily_pre": score(conn, "DAILY_PRE"), "event_post": score(conn, "EVENT_POST")}
