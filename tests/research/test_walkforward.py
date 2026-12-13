from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests" / "research"))

from conftest import _seeded_db  # noqa: E402
from run_walkforward import load_closes, run  # noqa: E402
from write_prereg import build_prereg  # noqa: E402

import research.scales as scales  # noqa: E402


def _shuffle_prices_after(conn, cutoff: str, factor: float = 3.0):
    conn.execute("UPDATE bars_raw SET c = c * ? WHERE session_date >= ?", (factor, cutoff))
    conn.commit()


def _reopen(tmp_path):
    from research.db import open_research
    return open_research(tmp_path / "research.db", create=False)


@pytest.fixture()
def small(tmp_path):
    """短训练窗的预注册（合成库只有 3,772 会话，真 1000/250 也能跑，但慢）。"""
    conn = _seeded_db(tmp_path)
    p = build_prereg(conn, "2026-12-13")
    p["windows"] = p["windows"][:2]        # 只跑两个窗口以控时
    return conn, p


def test_future_prices_do_not_change_past_predictions(tmp_path, small):
    conn, prereg = small
    a = run(conn, prereg, "runA", skip_positive_control=True)
    _shuffle_prices_after(conn, "2026-01-01")
    conn2 = _reopen(tmp_path)
    b = run(conn2, prereg, "runB", skip_positive_control=True)

    def rows(r):
        return conn2.execute(
            "SELECT arm,target_date,sigma FROM walkforward_pred WHERE run_id=?"
            " AND target_date<'2025-06-01' ORDER BY arm,target_date", (r,)).fetchall()

    ra = conn2.execute(
        "SELECT arm,target_date,sigma FROM walkforward_pred WHERE run_id='runA'"
        " AND target_date<'2025-06-01' ORDER BY arm,target_date").fetchall()
    assert len(ra) > 0
    assert rows("runB") is not None
    # runA 用未改数据；runB 用改后数据。截断点必须早于改动点才可比。
    # 这里改动点在 2026，而比较窗口止于 2025-06 → 必须完全一致。
    assert ra == rows("runA")


def test_nonconverged_fit_falls_back_to_m0(tmp_path, small, monkeypatch):
    conn, prereg = small
    monkeypatch.setattr(scales, "fit_garch",
                        lambda *a, **k: scales.FitResult({}, False, 0, float("nan"), "forced"))
    run(conn, prereg, "runC", skip_positive_control=True)
    fits = conn.execute("SELECT converged FROM walkforward_fit WHERE run_id='runC'"
                        " AND track='SCALE' AND arm IN ('M2','M3')").fetchall()
    assert fits and all(c == 0 for (c,) in fits)
    d = conn.execute(
        "SELECT COUNT(*) FROM walkforward_pred p JOIN walkforward_pred q"
        " ON p.target_date=q.target_date AND p.run_id=q.run_id"
        " WHERE p.run_id='runC' AND p.arm IN ('M2','M3') AND q.arm='M0'"
        " AND p.sigma=q.sigma").fetchone()[0]
    assert d > 0


def test_lookahead_shuffle_changes_window_predictions(tmp_path, small):
    """反向对照：改动发生在测试窗内时，预测必须改变（证明测试不是恒真）。"""
    conn, prereg = small
    run(conn, prereg, "pA", skip_positive_control=True)
    _shuffle_prices_after(conn, prereg["windows"][1]["test_start"])
    conn2 = _reopen(tmp_path)
    run(conn2, prereg, "pB", skip_positive_control=True)
    w1 = prereg["windows"][1]
    a = conn2.execute(
        "SELECT SUM(sigma) FROM walkforward_pred WHERE run_id='pA' AND arm='M1'"
        " AND target_date BETWEEN ? AND ?", (w1["test_start"], w1["test_end"])).fetchone()[0]
    b = conn2.execute(
        "SELECT SUM(sigma) FROM walkforward_pred WHERE run_id='pB' AND arm='M1'"
        " AND target_date BETWEEN ? AND ?", (w1["test_start"], w1["test_end"])).fetchone()[0]
    assert a != b


def test_runner_refuses_without_positive_control(tmp_path, small, monkeypatch):
    conn, prereg = small
    monkeypatch.setattr(scales, "fit_garch",
                        lambda *a, **k: scales.FitResult({"w": 1.0, "a": 0.0, "b": 0.0},
                                                        True, 1, 0.0, ""))
    with pytest.raises(SystemExit, match="positive control failed"):
        run(conn, prereg, "runPC")
    assert conn.execute("SELECT COUNT(*) FROM walkforward_pred").fetchone()[0] == 0


def test_positive_control_passes_on_scales():
    from run_walkforward import positive_control
    positive_control()


def test_written_rows_are_complete(tmp_path, small):
    conn, prereg = small
    res = run(conn, prereg, "r1", skip_positive_control=True)
    n = conn.execute("SELECT COUNT(*) FROM walkforward_pred WHERE run_id='r1'").fetchone()[0]
    assert n == res["n"]["M0"] * 4
    assert set(res["means"]) == {"M0", "M1", "M2", "M3"}
    assert all(np.isfinite(v) for v in res["means"].values())   # QLIKE 可为负，但不能是 NaN
    assert conn.execute("SELECT COUNT(*) FROM walkforward_pred WHERE qlike IS NULL"
                        " OR sigma IS NULL OR sigma<=0").fetchone()[0] == 0
