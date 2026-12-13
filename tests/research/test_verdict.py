from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from research.db import open_research  # noqa: E402
from research.verdict import block_bootstrap_ci, decide, evaluate  # noqa: E402

PREREG = {
    "prereg_sha256": "s" * 64,
    "windows": [{"window_id": "w00", "test_start": "2024-01-02", "test_end": "2024-01-06"},
                {"window_id": "w01", "test_start": "2024-01-09", "test_end": "2024-01-13"}],
    "bootstrap": {"block_mean": 20, "n": 2000, "seed": 20261213},
    "gate": {"mean_lt_zero": True, "ci95_upper_lt_zero": True, "window_win_rate": 0.60,
             "direction_calibration_slope": [0.5, 1.5]},
    "failure_rule": {"insufficient_evidence_missing_year_frac": 0.20},
    "calendar_years": {"2024": "OFFICIAL"},
    "arms_scale": ["M0", "M1", "M2", "M3"],
    "arms_direction": ["BASE", "LR8"],
}


def _db(tmp_path):
    return open_research(tmp_path / "r.db")


def _add(conn, run_id, arm, dates, qlike, track="SCALE", brier=None, p_up=None):
    if qlike is None:
        qlike = [0.0] * len(dates)
    blist = brier if isinstance(brier, (list, tuple)) else [brier] * len(dates)
    for d, q, b in zip(dates, qlike, blist):
        conn.execute(
            "INSERT INTO walkforward_pred VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (track, run_id, arm, d, d,
             None if track == "DIRECTION" else 0.01,
             None if track == "DIRECTION" else q,
             p_up, b if track == "DIRECTION" else None,
             0.001, 1))


DATES = [f"2024-01-{d:02d}" for d in range(2, 13)]


def _db_with_diffs(tmp_path, m2_minus_m0, m3_minus_m0=0.05, base=0.0, n=None):
    conn = _db(tmp_path)
    n = n or len(DATES)
    m0 = [base] * n
    m2 = [base + m2_minus_m0] * n
    m3 = [base + m3_minus_m0] * n
    for arm, q in (("M0", m0), ("M2", m2), ("M3", m3)):
        _add(conn, "runX", arm, DATES[:n], q)
    conn.commit()
    return conn


def test_bootstrap_ci_is_deterministic():
    d = np.random.default_rng(1).normal(0.05, 1.0, 500)
    assert block_bootstrap_ci(d, n=500) == block_bootstrap_ci(d, n=500)
    lo, hi = block_bootstrap_ci(np.full(500, -0.01), n=500)
    assert lo <= -0.01 <= hi and lo == pytest.approx(hi)   # 常数序列 → 零宽区间


def test_decide_no_gain_when_worse(tmp_path):
    conn = _db_with_diffs(tmp_path, m2_minus_m0=+0.01, m3_minus_m0=+0.02)
    r = decide(conn, "runX", PREREG)
    assert r["verdict"] == "NO_GAIN"


def test_decide_gain_and_top1_only(tmp_path):
    conn = _db_with_diffs(tmp_path, m2_minus_m0=-0.02, m3_minus_m0=+0.01)
    r = decide(conn, "runX", PREREG)
    assert r["top_arm"] == "M2"
    assert r["verdict"] == "GAIN"
    assert r["primary_diff"] < 0
    assert r["ci_hi"] < 0


def test_insufficient_when_unevidenced_years_dominate(tmp_path):
    conn = _db_with_diffs(tmp_path, m2_minus_m0=-0.02)
    p = dict(PREREG, calendar_years={"2024": "MISSING_OFFICIAL"})
    assert decide(conn, "runX", p)["verdict"] == "INSUFFICIENT_EVIDENCE"


def _calibrated_rows(conn, run_id, arm, base_p, spread, brier_each):
    outs = ([1.0, -1.0] * len(DATES))[:len(DATES)]
    for d, o, b in zip(DATES, outs, brier_each):
        p = base_p + spread * (1.0 if o > 0 else -1.0)   # 与结果同向 → 斜率≈1
        conn.execute(
            "INSERT INTO walkforward_pred VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            ("DIRECTION", run_id, arm, d, d, None, None, p, b, o, 1))


def test_direction_decide_compares_to_base(tmp_path):
    conn = _db(tmp_path)
    _calibrated_rows(conn, "dX", "BASE", 0.5, 0.10, [0.26] * len(DATES))
    _calibrated_rows(conn, "dX", "LR8", 0.5, 0.20, [0.20] * len(DATES))
    conn.commit()
    r = decide(conn, "dX", PREREG, track="DIRECTION")
    assert 0.5 <= r["calibration_slope"] <= 1.5
    assert r["top_arm"] == "LR8" and r["verdict"] == "GAIN"


def test_verdict_row_is_single_write(tmp_path):
    conn = _db_with_diffs(tmp_path, m2_minus_m0=-0.02)
    decide(conn, "runX", PREREG)
    import sqlite3
    with pytest.raises(sqlite3.IntegrityError, match="single-write"):
        conn.execute("UPDATE verdict SET primary_diff=0.99")


def test_direction_gate_rejects_bad_calibration(tmp_path):
    """次门：校准斜率必须落在 [0.5, 1.5]；极差校准 → NO_GAIN。"""
    conn = _db(tmp_path)
    n = len(DATES)
    # 概率 0.99 但只有一半上涨 → 斜率远小于 0.5
    ups = [1.0] * (n // 2) + [-1.0] * (n - n // 2)
    for arm, b in (("BASE", 0.30), ("LR8", 0.20)):
        conn.executemany(
            "INSERT INTO walkforward_pred VALUES ('DIRECTION','dY',?,?,?,? ,NULL,NULL,?,?,?,1)",
            []) if False else None
        for d, u in zip(DATES, ups):
            conn.execute(
                "INSERT INTO walkforward_pred VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                ("DIRECTION", "dY", arm, d, d, None, None,
                 0.99 if arm == "LR8" else 0.5, b, u, 1))
    conn.commit()
    r = decide(conn, "dY", PREREG, track="DIRECTION")
    assert r["verdict"] == "NO_GAIN"
    assert r["calibration_slope"] is not None
    assert not (0.5 <= r["calibration_slope"] <= 1.5)


def test_evaluate_excludes_out_of_window_rows(tmp_path):
    """in_test_window=0 的行（如 fit 区残留）不得进入均值/判决。"""
    conn = _db_with_diffs(tmp_path, m2_minus_m0=-0.02)
    baseline = evaluate(conn, "runX", PREREG)
    # 插一条窗口外、qlike 极负的 M0 行：若被计入，M0 均值暴跌 → diff 转正 → NO_GAIN
    conn.execute(
        "INSERT INTO walkforward_pred VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        ("SCALE", "runX", "M0", "2024-01-01", "2024-01-01", 0.01, -99.0,
         None, None, 0.001, 0))
    conn.commit()
    r = evaluate(conn, "runX", PREREG)
    assert r["primary_diff"] == pytest.approx(baseline["primary_diff"])
    assert r["verdict"] == baseline["verdict"] == "GAIN"


@pytest.mark.parametrize("bad_gate", [
    {"mean_lt_zero": False, "ci95_upper_lt_zero": True, "window_win_rate": 0.60,
     "direction_calibration_slope": [0.5, 1.5]},
    {"mean_lt_zero": True, "ci95_upper_lt_zero": False, "window_win_rate": 0.60,
     "direction_calibration_slope": [0.5, 1.5]},
    {"mean_lt_zero": None, "ci95_upper_lt_zero": True, "window_win_rate": 0.60,
     "direction_calibration_slope": [0.5, 1.5]},
])
def test_gate_not_true_raises_systemexit(tmp_path, bad_gate):
    """门禁必须显式声明 true；任何非 True（含 None/缺键）→ SystemExit。"""
    conn = _db_with_diffs(tmp_path, m2_minus_m0=-0.02)
    p = dict(PREREG, gate=bad_gate)
    with pytest.raises(SystemExit):
        evaluate(conn, "runX", p)


def test_single_arm_raises_runtimeerror(tmp_path):
    """只有 base 臂有预测 → 无法配对比较 → RuntimeError。"""
    conn = _db(tmp_path)
    _add(conn, "runZ", "M0", DATES, [0.0] * len(DATES))
    conn.commit()
    with pytest.raises(RuntimeError, match=">=2 arms"):
        evaluate(conn, "runZ", PREREG)


def test_evaluate_does_not_write(tmp_path):
    """evaluate 是纯重算：不得写 verdict 表（写入是 decide 的职责）。"""
    conn = _db_with_diffs(tmp_path, m2_minus_m0=-0.02)
    evaluate(conn, "runX", PREREG)
    cnt = conn.execute("SELECT COUNT(*) FROM verdict").fetchone()[0]
    assert cnt == 0
