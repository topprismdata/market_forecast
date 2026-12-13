"""覆盖率回测的门必须非空转：判定分支与变异各钉一条。

回归背景（2026-12-13 实测）：h=1 中央区间 0.827、z_std 1.173，按预注册带 [0.85,1.18] 判 PASS；
h≥5 未做 √h 缩放，覆盖 0.26–0.47，属预期内诊断而非失败。
"""
import json
import math
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
import coverage_backtest as cb  # noqa: E402
import run_daily  # noqa: E402


def db_with(n=200, daily=0.001, noise=0.0):
    """合成 SPY：确定性趋势 + 可选噪声；足够长以跨过 61 根输入窗。"""
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE daily_observation (asset_id TEXT, session_date TEXT, c REAL)")
    # 没有 session_calendar → OFFICIAL 档起点回退到假日表首年（2026），夹具整体落 PROVISIONAL
    conn.execute("CREATE TABLE session_calendar (asset_id TEXT, session_date TEXT, source TEXT)")
    import datetime as dt
    d = dt.date(2025, 1, 2)
    px = 100.0
    for i in range(n):
        while d.weekday() >= 5:
            d += dt.timedelta(days=1)
        px *= (1 + daily + (noise if i % 2 else -noise))
        conn.execute("INSERT INTO daily_observation VALUES ('SPY',?,?)", (d.isoformat(), px))
        d += dt.timedelta(days=1)
    return conn


def h1(res):
    # 合成夹具没有 session_calendar 且年份在官方假日表前 → 落 PROVISIONAL 档；
    # 档位规则本身由 test_prereg_frozen 与 test_official_tier_needs_calendar 钉住。
    st = res["horizons"]["h=1"]
    return st["all"] if st["all"]["n"] else st["history_provisional"]


def test_zero_volatility_is_refused_not_faked():
    """常数收益 → sigma=0 → 位置尺度族无定义：predict 必须拒绝，不许编一个区间。"""
    conn = db_with(noise=0.0)
    sessions = [r[0] for r in conn.execute(
        "SELECT session_date FROM daily_observation ORDER BY session_date")]
    with pytest.raises(SystemExit):
        run_daily.predict(conn, "SPY", sessions[90])


def test_mis_specified_sigma_lands_overcovered():
    """合成序列的真实步长 0.02，但 sigma 估成 0.01：区间必然过宽 → 判 OVERCOVER。

    夹具只有 PROVISIONAL 档，所以把该档统计提到判决位再判；判决函数本身只认 OFFICIAL 档
    （见 test_verdict_reads_official_tier_only）。
    """
    res = cb.run(db_with(n=300, noise=0.01), "SPY")
    assert h1(res)["coverage"] == 1.0
    res["horizons"]["h=1"]["all"] = res["horizons"]["h=1"]["history_provisional"]
    assert cb.verdict(res)[0] == "OVERCOVER"


def test_verdict_reads_official_tier_only():
    """PROVISIONAL 档再多再好，也不能把 INSUFFICIENT 翻成 PASS。"""
    res = cb.run(db_with(n=300, noise=0.01), "SPY")
    assert cb.verdict(res)[0] == "INSUFFICIENT"


def test_band_edges_are_exclusive_on_the_outside():
    """判定带 [0.72,0.88] 是闭区间，带外才判反；直接喂构造结果钉住边界语义。"""
    def fake(cov, z):
        return {"horizons": {"h=1": {"all": {"n": 400, "coverage": cov, "z_std": z}}}}
    assert cb.verdict(fake(0.72, 1.0))[0] == "PASS"
    assert cb.verdict(fake(0.88, 1.0))[0] == "PASS"
    assert cb.verdict(fake(0.719, 1.0))[0] == "UNDERCOVER"
    assert cb.verdict(fake(0.881, 1.0))[0] == "OVERCOVER"
    assert cb.verdict(fake(0.80, 1.19))[0] == "SCALE_MISMATCH"
    assert cb.verdict(fake(0.80, 0.84))[0] == "SCALE_MISMATCH"


def test_insufficient_below_200_samples():
    res = cb.run(db_with(n=150, noise=0.002), "SPY")
    assert cb.verdict(res)[0] == "INSUFFICIENT"


def test_horizon_scaling_absent_shows_undercoverage():
    """没有 √h 缩放：h=21 必须显著低于 80%，作为诊断证据。"""
    res = cb.run(db_with(n=300, noise=0.003), "SPY")
    st = res["horizons"]["h=21"]
    cov = (st["all"] if st["all"]["n"] else st["history_provisional"])["coverage"]
    assert cov < 0.6


def test_binom_two_sided_extremes():
    assert cb.binom_two_sided(0, 10, 0.5) == pytest.approx(2 / 1024, rel=1e-6)
    assert cb.binom_two_sided(5, 10, 0.5) == pytest.approx(1.0, rel=1e-6)


def test_predict_is_the_only_model_path():
    """回测与生产共用 predict：改 run_daily.ALPHA 两者同步变，不允许各写一套。"""
    conn = db_with(n=120, noise=0.002)
    sessions = [r[0] for r in conn.execute(
        "SELECT session_date FROM daily_observation ORDER BY session_date")]
    t = sessions[90]
    a0 = run_daily.predict(conn, "SPY", t)
    run_daily.ALPHA = 0.1
    try:
        a1 = run_daily.predict(conn, "SPY", t)
    finally:
        run_daily.ALPHA = 0.0
    assert a0["p_up"] == 0.5
    assert a1["p_up"] != 0.5
    assert a0["quantiles"] != a1["quantiles"]


def test_official_tier_excludes_pre_table_years():
    """官方假日表从 2026 起：2025 的样本只能进 PROVISIONAL 档，不能混进判决档。"""
    conn = db_with(n=300, noise=0.003)          # 全在 2025
    res = cb.run(conn, "SPY")
    assert res["horizons"]["h=1"]["all"]["n"] == 0
    assert res["horizons"]["h=1"]["history_provisional"]["n"] > 0


def test_prereg_frozen():
    p = ROOT / "docs/research/coverage-backtest-prereg-2026-12-13.json"
    d = json.loads(p.read_text())
    assert d["acceptance"]["pass_band"] == [0.72, 0.88]
    assert d["interval_scaling"].startswith("NONE")
    assert d["label"] == "BACKTEST"
