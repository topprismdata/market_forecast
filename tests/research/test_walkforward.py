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


def _pred_rows(conn2, run_id):
    """(arm, target_date) -> (sigma, qlike, realized_return)。"""
    return {(arm, d): (s, q, t) for arm, d, s, q, t in conn2.execute(
        "SELECT arm, target_date, sigma, qlike, realized_return"
        " FROM walkforward_pred WHERE run_id=?", (run_id,))}


def test_future_prices_do_not_change_past_predictions(tmp_path, small):
    """C2（评审整改重写）：在 w0 测试窗中点改价，相等区逐行全等、必变区逐行必变。

    相等区（target_date < cutoff）：任何臂的 σ/qlike/收益都不得读取 cutoff 之后的
    收盘价——逐行逐位全等（前视泄漏检测）。
    必变区（target_date >= cutoff）分两带：
      带 A [cutoff, cutoff+M0_window]：cutoff 当日收益被改，且仍在 M0 滚动窗内、
        进入 M1 全前缀 EWMA 与 M2/M3 递推——全臂逐行必变；
      带 B (> cutoff+M0_window)：M1/M2/M3 的全前缀/递推仍携带改动——逐行必变；
        M0 的 60 日窗已滚出被改收益，允许逐位相同（窗口估计量的正确行为，非泄漏）。
    """
    conn, prereg = small
    run(conn, prereg, "runA", skip_positive_control=True)
    dates, _ = load_closes(conn)
    w0 = prereg["windows"][0]
    win = prereg["scale_model"]["M0_window"]
    i0, i1 = dates.index(w0["test_start"]), dates.index(w0["test_end"])
    ic = (i0 + i1) // 2
    cutoff = dates[ic]
    band_a = set(dates[ic:ic + win + 1])          # cutoff .. cutoff+win（含）
    _shuffle_prices_after(conn, cutoff)
    conn2 = _reopen(tmp_path)
    run(conn2, prereg, "runB", skip_positive_control=True)

    ra, rb = _pred_rows(conn2, "runA"), _pred_rows(conn2, "runB")
    assert set(ra) == set(rb) and len(ra) > 0
    n_eq = n_ch = 0
    for (arm, d), row in ra.items():
        if d < cutoff:
            assert rb[(arm, d)] == row, f"lookahead leak: {arm} {d}"
            n_eq += 1
        elif d in band_a:
            assert rb[(arm, d)] != row, f"change not propagated: {arm} {d}"
            n_ch += 1
        elif arm != "M0":
            assert rb[(arm, d)] != row, f"change not propagated: {arm} {d}"
            n_ch += 1
    assert n_eq > 0 and n_ch > 0   # 非空转


def test_target_day_close_does_not_change_its_own_sigma(tmp_path, small):
    """target 日收盘价不变性：改 c[t] 不得影响 target t 的 σ（σ 只读 y[:t]），
    但 t 日的收益与 qlike 必须变。抓住 y[:i]→y[:i+1] 类前视变异。"""
    conn, prereg = small
    run(conn, prereg, "IA", skip_positive_control=True)
    dates, _ = load_closes(conn)
    w0 = prereg["windows"][0]
    i0, i1 = dates.index(w0["test_start"]), dates.index(w0["test_end"])
    t = dates[(i0 + i1) // 2]
    conn.execute("UPDATE bars_raw SET c = c * 2 WHERE session_date = ?", (t,))
    conn.commit()
    conn2 = _reopen(tmp_path)
    run(conn2, prereg, "IB", skip_positive_control=True)

    def rows(run_id):
        return {arm: (s, q, t_) for arm, s, q, t_ in conn2.execute(
            "SELECT arm, sigma, qlike, realized_return FROM walkforward_pred"
            " WHERE run_id=? AND target_date=?", (run_id, t))}

    ra, rb = rows("IA"), rows("IB")
    assert set(ra) == {"M0", "M1", "M2", "M3"}
    for arm in ra:
        assert ra[arm][0] == rb[arm][0], f"{arm}: sigma moved with target-day close"
        assert ra[arm][2] != rb[arm][2], f"{arm}: target return unchanged"
        assert ra[arm][1] != rb[arm][1], f"{arm}: qlike unchanged"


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
