"""T1–T7 负例测试：先证明约束能拦住错，再谈模型。

每个测试都是「非法状态必须被拒绝」，并用一条正例证明拒绝来自该约束而不是别处。
变异测试：tests/mutants 下的两个补丁去掉对应守门后，必被本套测试抓到。
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ledger.calendar import nyse_sessions  # noqa: E402
from ledger.ledger import (  # noqa: E402
    HORIZONS, Forecast, LedgerError, connect, chain_head, expected_sessions, horizon_h,
    insert_forecast, record_outcome, record_void, score, settle_and_score,
)

ASSET = "SPY"
START = "2026-01-02"


def business_days(n: int, start: str = START) -> list[str]:
    import datetime as dt
    d = dt.date.fromisoformat(start)
    out = []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


@pytest.fixture()
def conn(tmp_path):
    c = connect(tmp_path / "ledger.db")
    return c


def add_calendar(conn, days):
    conn.executemany(
        "INSERT INTO session_calendar(asset_id, session_date, source) VALUES (?,?,'TEST')",
        [(ASSET, d) for d in days],
    )
    conn.commit()


def seed(conn, n=40, start=START, closes=None):
    # 用 DERIVED NYSE 日历播种（与结算侧 expected_sessions 同源），假日不产生观测。
    import datetime as dt
    end = (dt.date.fromisoformat(start) + dt.timedelta(days=4 * n + 30)).isoformat()
    days = nyse_sessions(ASSET, start, end)[:n]
    for i, d in enumerate(days):
        px = (closes[i] if closes else 100.0 + (i % 5))
        conn.execute(
            "INSERT INTO daily_observation VALUES (?,?,?,?,?,?,?,?)",
            (ASSET, d, px, px, px, px, f"snap-{d}", f"{d}T21:00:00+00:00"),
        )
    conn.commit()
    return days


def date_of(i: int) -> str:
    return business_days(400)[i]


def fc(days, idx: int = 10, horizon="H_CLOSE_1", family="DAILY_PRE", model="m1",
       issued=None, tgt_idx=None, revision_of=None, reason=None, p_up=0.55,
       is_production=1):
    tgt_idx = idx + 1 if tgt_idx is None else tgt_idx
    return Forecast(
        asset_id=ASSET, layer="MACRO", horizon_id=horizon,
        target_date=days[tgt_idx] if tgt_idx < len(days) else f"2026-12-{tgt_idx:02d}",
        batch_id=f"B-{date_of(idx)}", forecast_family=family, model_id=model,
        issued_at=issued or f"{date_of(idx)}T07:00:00-05:00",
        p_up=p_up, quantiles=(-0.02, -0.01, 0.0, 0.01, 0.02),
        model_hash="mh", protocol_hash="ph", input_hash="ih",
        revision_of=revision_of, revision_reason=reason, is_production=is_production,
    )


# ---------------- NYSE DERIVED 日历锚点 ----------------
def test_nyse_sessions_anchor_holidays():
    """README 锚点：2026-01-01、2026-07-03、2027-07-05、2027-12-24 休市；01-02、07-06 开市。"""
    sessions = set(nyse_sessions(ASSET, "2026-01-01", "2028-12-31"))
    for d in ("2026-01-01", "2026-07-03", "2027-07-05", "2027-12-24"):
        assert d not in sessions, f"{d} 应为休市日"
    for d in ("2026-01-02", "2026-07-06"):
        assert d in sessions, f"{d} 应为交易日"


def test_nyse_sessions_out_of_range_rejected():
    """表外年份禁止外推（快照只覆盖 2026–2028）。"""
    with pytest.raises(LedgerError, match="calendar out of range"):
        nyse_sessions(ASSET, "2029-01-01", "2029-12-31")
    with pytest.raises(LedgerError, match="calendar out of range"):
        nyse_sessions(ASSET, "2025-12-30", "2026-01-05")


# ---------------- horizon registry（计划 §1） ----------------
def test_horizon_registry_tiers_and_unknown_rejected():
    assert HORIZONS["H_CLOSE_1"].tier == "PRIMARY"
    assert HORIZONS["H_CLOSE_5"].tier == "PRIMARY"
    assert HORIZONS["H_CLOSE_10"].tier == "DESCRIPTIVE"  # 权威裁决：H_CLOSE_10 归 DESCRIPTIVE
    assert HORIZONS["H_CLOSE_21"].tier == "DESCRIPTIVE"
    assert HORIZONS["H_CLOSE_63"].tier == "UNTESTABLE"
    assert HORIZONS["H_CLOSE_252"].tier == "UNTESTABLE"
    assert horizon_h("H_CLOSE_10") == 10
    with pytest.raises(LedgerError, match="unknown horizon"):
        horizon_h("H_CLOSE_7")


# ---------------- T1 同 target 重复发布 ----------------
def test_t1_duplicate_publish_rejected(conn):
    days = seed(conn)
    insert_forecast(conn, fc(days))
    with pytest.raises(LedgerError, match="UNIQUE|unique"):
        insert_forecast(conn, fc(days))
    assert conn.execute("SELECT COUNT(*) FROM forecast_ledger").fetchone()[0] == 1


def test_t1_control_shadow_model_allowed(conn):
    """影子模型（is_production=0）不受正式预测唯一索引约束，可并存。"""
    days = seed(conn)
    insert_forecast(conn, fc(days))
    insert_forecast(conn, fc(days, model="shadow", is_production=0))
    assert conn.execute("SELECT COUNT(*) FROM forecast_ledger").fetchone()[0] == 2


def test_t1_production_duplicate_different_model_rejected(conn):
    """正式预测同一目标同一族只允许一条——换 model_id 不能绕过。"""
    days = seed(conn)
    insert_forecast(conn, fc(days, model="m1"))
    with pytest.raises(LedgerError, match="UNIQUE|unique"):
        insert_forecast(conn, fc(days, model="m2"))
    assert conn.execute("SELECT COUNT(*) FROM forecast_ledger").fetchone()[0] == 1


def test_t1_shadow_does_not_pollute_production_score(conn):
    days = seed(conn)
    insert_forecast(conn, fc(days, model="m1", p_up=0.9))
    insert_forecast(conn, fc(days, model="shadow", is_production=0, p_up=0.99))
    record_outcome(conn, ASSET, "H_CLOSE_1", days[11], f"{days[11]}T21:05:00+00:00")
    prod = score(conn, "DAILY_PRE")
    assert prod["n"] == 1
    assert prod["brier"] == pytest.approx((0.9 - 1.0) ** 2)  # 只算正式模型
    both = score(conn, "DAILY_PRE", include_shadow=True)
    assert both["n"] == 2
    assert both["brier"] == pytest.approx(((0.9 - 1.0) ** 2 + (0.99 - 1.0) ** 2) / 2)
    assert both["brier"] < prod["brier"]  # 影子更准也不许动正式分母


def test_is_production_check_rejects_other_values(conn):
    days = seed(conn)
    with pytest.raises(LedgerError, match="CHECK"):
        insert_forecast(conn, fc(days, is_production=2))
    assert conn.execute("SELECT COUNT(*) FROM forecast_ledger").fetchone()[0] == 0


# ---------------- T2 篡改已发布预测 ----------------
def test_t2_update_published_forecast_rejected(conn):
    days = seed(conn)
    fid = insert_forecast(conn, fc(days))
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        conn.execute("UPDATE forecast_ledger SET p_up=0.99 WHERE forecast_id=?", (fid,))
    assert conn.execute("SELECT p_up FROM forecast_ledger WHERE forecast_id=?", (fid,)).fetchone()[0] == 0.55


def test_t2_delete_rejected(conn):
    days = seed(conn)
    fid = insert_forecast(conn, fc(days))
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        conn.execute("DELETE FROM forecast_ledger WHERE forecast_id=?", (fid,))


# ---------------- T3 发布时点 ----------------
def test_t3_daily_pre_after_0725_rejected(conn):
    days = seed(conn)
    with pytest.raises(LedgerError, match="must be issued before 07:25"):
        insert_forecast(conn, fc(days, issued=f"{days[10]}T07:26:00-05:00"))
    assert conn.execute("SELECT COUNT(*) FROM forecast_ledger").fetchone()[0] == 0


def test_t3_daily_pre_just_before_0725_allowed(conn):
    days = seed(conn)
    insert_forecast(conn, fc(days, issued=f"{days[10]}T07:24:59-05:00"))


def test_t3_event_post_before_release_rejected(conn):
    days = seed(conn)
    # EVENT_POST 不得早于 08:30 发布时点（否则就是拿发布前信息冒充事件后）
    with pytest.raises(LedgerError, match=r"EVENT_POST must be issued in \[08:30, 08:35\]"):
        insert_forecast(conn, fc(days, family="EVENT_POST", issued=f"{days[10]}T08:00:00-05:00"))
    # 08:35:00 整合法（计划 §4：闭区间），08:35:01 才是越界
    insert_forecast(conn, fc(days, family="EVENT_POST", model="m2", issued=f"{days[10]}T08:35:00-05:00"))
    with pytest.raises(LedgerError, match=r"\[08:30, 08:35\]"):
        insert_forecast(conn, fc(days, family="EVENT_POST", model="m3", issued=f"{days[10]}T08:35:01-05:00"))


def test_t3_event_post_at_0835_allowed_and_scored_separately(conn):
    days = seed(conn)
    insert_forecast(conn, fc(days, model="m2"))
    insert_forecast(conn, fc(days, family="EVENT_POST", issued=f"{days[10]}T08:32:00-05:00"))
    record_outcome(conn, ASSET, "H_CLOSE_1", days[11], f"{days[11]}T21:05:00+00:00")
    assert score(conn, "DAILY_PRE")["n"] == 1
    assert score(conn, "EVENT_POST")["n"] == 1


def test_t3_cutoff_is_family_specific(conn):
    """EVENT_POST 同一目标可以再有一条 DAILY_PRE（不同族、可分别评分）。"""
    days = seed(conn)
    insert_forecast(conn, fc(days))
    insert_forecast(conn, fc(days, family="EVENT_POST", issued=f"{days[10]}T08:32:00-05:00"))
    assert chain_head(conn)[1] == 2


# ---------------- T4 修订语义 ----------------
def test_t4_revision_must_share_target_key_and_family(conn):
    days = seed(conn)
    fid = insert_forecast(conn, fc(days))
    # 滚动预测（明天的新目标）不得冒充对今天预测的修正
    rolling = fc(days, idx=11, tgt_idx=12, revision_of=fid, reason="oops")
    with pytest.raises(LedgerError, match="rolling"):
        insert_forecast(conn, rolling)


def test_t4_revision_same_target_allowed(conn):
    days = seed(conn)
    fid = insert_forecast(conn, fc(days))
    rev = fc(days, model="m1", revision_of=fid, reason="new macro print",
             issued=f"{days[10]}T06:00:00-05:00", p_up=0.62)
    insert_forecast(conn, rev)
    assert conn.execute("SELECT COUNT(*) FROM forecast_ledger").fetchone()[0] == 2


def test_t4_revision_of_unknown_id_rejected(conn):
    days = seed(conn)
    with pytest.raises(LedgerError, match="unknown forecast"):
        insert_forecast(conn, fc(days, revision_of="fc_nope", reason="x"))


def test_t4_revision_reason_required_by_check(conn):
    days = seed(conn)
    fid = insert_forecast(conn, fc(days))
    with pytest.raises(LedgerError):
        insert_forecast(conn, fc(days, revision_of=fid, reason=None))


# ---------------- T5 评级族隔离 ----------------
def test_t5_scores_never_mix_families(conn):
    days = seed(conn)
    insert_forecast(conn, fc(days))
    insert_forecast(conn, fc(days, family="EVENT_POST", issued=f"{days[10]}T08:32:00-05:00"))
    record_outcome(conn, ASSET, "H_CLOSE_1", days[11], f"{days[11]}T21:05:00+00:00")
    pre = score(conn, "DAILY_PRE")
    post = score(conn, "EVENT_POST")
    assert pre["n"] == 1 and post["n"] == 1
    assert pre["brier"] == pytest.approx(post["brier"])  # 同 outcome，但两条独立记录
    assert score(conn, "NOPE" if False else "DAILY_PRE", model_id="shadow")["n"] == 0


def test_t5_unknown_family_rejected(conn):
    days = seed(conn)
    with pytest.raises(LedgerError):
        score(conn, "MERGED")


# ---------------- T6 缺数据 → VOID，不填充 ----------------
def test_t6_missing_day_is_void_not_filled(conn):
    days = seed(conn)
    add_calendar(conn, days)
    # 删掉 h=5 窗口中的第 3 个交易日
    gap = days[13]
    conn.execute("DELETE FROM daily_observation WHERE asset_id=? AND session_date=?", (ASSET, gap))
    conn.commit()
    fc5 = fc(days, horizon="H_CLOSE_5", tgt_idx=14)
    insert_forecast(conn, fc5)
    with pytest.raises(LedgerError, match="VOID_NOT_SETTLED"):
        record_outcome(conn, ASSET, "H_CLOSE_5", days[14], f"{days[20]}T21:05:00+00:00")
    assert conn.execute("SELECT COUNT(*) FROM outcome_ledger").fetchone()[0] == 0


def test_t6_gap_never_becomes_single_day_return(conn):
    """缺口横跨预测窗口时，不得把跨日收益当单日结算。"""
    days = seed(conn, n=6)
    add_calendar(conn, days)
    conn.execute("DELETE FROM daily_observation WHERE asset_id=? AND session_date=?", (ASSET, days[3]))
    conn.commit()
    # base=days[2]（T-1），h=1 需要 days[3] 恰为下一交易日；它缺失 → VOID
    with pytest.raises(LedgerError, match="VOID_NOT_SETTLED"):
        record_outcome(conn, ASSET, "H_CLOSE_1", days[4], "2026-01-20T21:05:00+00:00")


def test_t6_outcome_computed_from_observations_only(conn):
    days = seed(conn, n=30, closes=[100.0 + i for i in range(30)])
    add_calendar(conn, days)
    insert_forecast(conn, fc(days, idx=10))
    record_outcome(conn, ASSET, "H_CLOSE_1", days[11], f"{days[11]}T21:05:00+00:00")
    r = conn.execute("SELECT realized_return FROM outcome_ledger").fetchone()[0]
    # base = days[10] = 110.0, end = days[11] = 111.0 —— 只从 daily_observation 现算
    assert r == pytest.approx(111.0 / 110.0 - 1.0)


def test_t6_outcome_before_availability_rejected(conn):
    days = seed(conn)
    add_calendar(conn, days)
    with pytest.raises(LedgerError, match="precedes data availability"):
        record_outcome(conn, ASSET, "H_CLOSE_1", days[11], f"{days[11]}T12:00:00+00:00")


# ---------------- T7 分母完整：四个分支互斥且全部计数 ----------------
def test_t7_settlement_partition_has_no_hidden_branch(conn):
    days = seed(conn, n=30)
    add_calendar(conn, days)
    insert_forecast(conn, fc(days, idx=10, tgt_idx=11))            # 可结算
    insert_forecast(conn, fc(days, idx=10, horizon="H_CLOSE_21", tgt_idx=11))  # 未到期
    insert_forecast(conn, fc(days, idx=10, horizon="H_CLOSE_5", tgt_idx=11))   # 缺日 → orphan
    conn.execute("DELETE FROM daily_observation WHERE asset_id=? AND session_date=?", (ASSET, days[13]))
    conn.commit()
    report = settle_and_score(conn)
    total = report["settled"] + report["void"] + report["pending"] + report["orphan"]
    n_fc = conn.execute("SELECT COUNT(*) FROM forecast_ledger").fetchone()[0]
    assert total == n_fc, f"分母缺口: {total} counted vs {n_fc} rows"
    assert report["settled"] == 1
    assert report["orphan"] == 1          # 有缺口，不是"未到期"
    assert report["pending"] == 1         # 21 日 horizon 没到期
    assert report["void"] == 0
    # orphan 必须落 VOID 台账，不得静默丢失
    assert conn.execute("SELECT reason FROM void_ledger").fetchone()[0] == "DATA_GAP"


def test_t7_orphan_is_distinguishable_from_pending(conn):
    """有官方日历 + 数据缺口 → orphan；无日历 → 只能 pending，并如实标注覆盖。"""
    days = seed(conn, n=30)
    add_calendar(conn, days)
    insert_forecast(conn, fc(days, horizon="H_CLOSE_5", tgt_idx=11))
    conn.execute("DELETE FROM daily_observation WHERE asset_id=? AND session_date=?", (ASSET, days[13]))
    conn.commit()
    rep = settle_and_score(conn)
    assert (rep["orphan"], rep["pending"]) == (1, 0)

    conn2 = connect(":memory:")
    d2 = seed(conn2, n=20)
    insert_forecast(conn2, fc(d2, horizon="H_CLOSE_5", idx=10, tgt_idx=11))  # 需 days[11..15]
    conn2.execute("DELETE FROM daily_observation WHERE asset_id=? AND session_date=?", (ASSET, d2[13]))
    conn2.commit()
    rep2 = settle_and_score(conn2)
    # 无官方日历，但观测年份在 NYSE 假日表内 → DERIVED：缺口仍可见，且 VOID 必须标注推导来源
    assert (rep2["orphan"], rep2["pending"]) == (1, 0)
    assert rep2["calendar_coverage"][ASSET] == "DERIVED"
    detail = conn2.execute("SELECT detail FROM void_ledger").fetchone()[0]
    assert "derived=true" in detail


def test_t7_out_of_range_calendar_is_pending_not_orphan(conn):
    """观测年份越界（2029）→ coverage NONE：缺口不可见，结算判 pending 而非 orphan。"""
    for d in ("2029-01-04", "2029-01-05", "2029-01-08"):
        conn.execute(
            "INSERT INTO daily_observation VALUES (?,?,?,?,?,?,?,?)",
            (ASSET, d, 100.0, 100.0, 100.0, 100.0, f"snap-{d}", f"{d}T21:00:00+00:00"),
        )
    conn.commit()
    insert_forecast(conn, Forecast(
        asset_id=ASSET, layer="MACRO", horizon_id="H_CLOSE_1", target_date="2029-01-08",
        batch_id="B-2029-01-05", forecast_family="DAILY_PRE", model_id="m1",
        issued_at="2029-01-05T07:00:00-05:00",
        p_up=0.55, quantiles=(-0.02, -0.01, 0.0, 0.01, 0.02),
        model_hash="mh", protocol_hash="ph", input_hash="ih",
    ))
    # 制造缺口：目标日观测缺失
    conn.execute(
        "DELETE FROM daily_observation WHERE asset_id=? AND session_date='2029-01-08'", (ASSET,)
    )
    conn.commit()
    rep = settle_and_score(conn)
    assert rep["calendar_coverage"][ASSET] == "NONE"
    assert (rep["orphan"], rep["pending"]) == (0, 1)


def test_expected_sessions_out_of_range_raises(conn):
    """表外年份（无官方日历）：必须抛错，不回落已落库序列（防"有数据就当日历"）。"""
    for d in ("2029-01-04", "2029-01-05", "2029-01-08"):
        conn.execute(
            "INSERT INTO daily_observation VALUES (?,?,?,?,?,?,?,?)",
            (ASSET, d, 100.0, 100.0, 100.0, 100.0, f"snap-{d}", f"{d}T21:00:00+00:00"),
        )
    conn.commit()
    with pytest.raises(LedgerError, match="calendar out of range"):
        expected_sessions(conn, ASSET, "2029-01-05", 5)


def test_expected_sessions_beyond_table_end_raises(conn):
    """逼近表尾：OFFICIAL 路径仍可用；删掉官方日历后 DERIVED 必须抛错，绝不回落已落库序列。"""
    days = business_days(5, "2028-12-25")  # 2028-12-25 为周一 → 12-25..12-29（仅跳周末）
    add_calendar(conn, days)
    assert expected_sessions(conn, ASSET, "2028-12-26", 2) == ["2028-12-27", "2028-12-28"]
    conn.execute("DELETE FROM session_calendar")
    conn.commit()
    # 窗口 2028-12-28..2029-02-12 溢出表尾 → nyse_sessions 抛 calendar out of range；
    # 若未来窗口长度改动使表内推导不足 h，则抛 calendar window truncated——两条路径都不许回落。
    with pytest.raises(LedgerError, match="calendar out of range|calendar window truncated"):
        expected_sessions(conn, ASSET, "2028-12-27", 4)


def test_t7_calendar_none_record_outcome_rejected(conn):
    """cov NONE：record_outcome 必须抛错（缺口检测不保证），settle_and_score 判 pending。"""
    for d in ("2029-01-04", "2029-01-05", "2029-01-08"):
        conn.execute(
            "INSERT INTO daily_observation VALUES (?,?,?,?,?,?,?,?)",
            (ASSET, d, 100.0, 100.0, 100.0, 100.0, f"snap-{d}", f"{d}T21:00:00+00:00"),
        )
    conn.commit()
    insert_forecast(conn, Forecast(
        asset_id=ASSET, layer="MACRO", horizon_id="H_CLOSE_1", target_date="2029-01-08",
        batch_id="B-2029-01-05", forecast_family="DAILY_PRE", model_id="m1",
        issued_at="2029-01-05T07:00:00-05:00",
        p_up=0.55, quantiles=(-0.02, -0.01, 0.0, 0.01, 0.02),
        model_hash="mh", protocol_hash="ph", input_hash="ih",
    ))
    with pytest.raises(LedgerError, match="calendar NONE"):
        record_outcome(conn, ASSET, "H_CLOSE_1", "2029-01-08", "2029-01-08T21:05:00+00:00")
    rep = settle_and_score(conn)
    assert rep["calendar_coverage"][ASSET] == "NONE"
    assert (rep["settled"], rep["void"], rep["orphan"], rep["pending"]) == (0, 0, 0, 1)


# ---------------- 额外：链头与不可变 ----------------
def test_chain_head_advances_exactly_one(conn):
    days = seed(conn)
    head0, seq0 = chain_head(conn)
    insert_forecast(conn, fc(days))
    head1, seq1 = chain_head(conn)
    assert seq1 == seq0 + 1 and head1 != head0
    with pytest.raises(sqlite3.DatabaseError, match="advance exactly one link"):
        conn.execute("UPDATE chain_head SET seq=seq+2 WHERE name='forecast_ledger'")


def test_chain_head_points_at_last_forecast(conn):
    days = seed(conn)
    insert_forecast(conn, fc(days))
    head, _ = chain_head(conn)
    row = conn.execute("SELECT forecast_hash FROM forecast_ledger WHERE prev_hash='GENESIS'").fetchone()
    assert row[0] == head


# ---------------- 失败回滚：拒绝时不留半条链 ----------------
def test_rejected_insert_leaves_no_partial_row(conn):
    days = seed(conn)
    head0 = chain_head(conn)
    with pytest.raises(LedgerError):
        insert_forecast(conn, fc(days, issued=f"{days[10]}T09:00:00-05:00"))
    assert chain_head(conn) == head0
    assert conn.execute("SELECT COUNT(*) FROM forecast_ledger").fetchone()[0] == 0


# ---------------- 反前视 ----------------
def test_forecast_needs_prior_observation(conn):
    with pytest.raises(LedgerError, match="no observation"):
        insert_forecast(conn, fc(["2026-06-01", "2026-06-02"], issued="2026-06-01T07:00:00-04:00"))


def test_target_must_be_after_last_known_session(conn):
    days = seed(conn)
    with pytest.raises(LedgerError, match="no look-ahead"):
        insert_forecast(conn, fc(days, tgt_idx=10))  # 目标 = 预测日当天（已发生区间）


def test_void_reason_whitelisted(conn):
    with pytest.raises(LedgerError):
        record_void(conn, "SPY|H_CLOSE_1|2026-01-05", "MODEL_WAS_WRONG")
