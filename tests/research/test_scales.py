"""Task 5 测试：四臂尺度估计器 M0–M3 + GARCH 正控（spec §4.2/§4.3）。

正控两道门（控制器裁决 1）：
  (a) 拟合参数相对误差 < 20%（omega/alpha/beta）；GJR gamma < 30%。
  (b) 拟合 LL 不劣于真实参数下的 LL − 1e-3（同一递归、丢弃常数项的高斯 QMLE）。
"""
from __future__ import annotations

import numpy as np
import pytest

from research.scales import (
    fit_garch,
    garch_loglik,
    garch_sigma_path,
    sigma_m0,
    sigma_m1,
    sigma_m2_or_m3,
)


def _sim(w=0.02, a=0.08, b=0.90, g=0.0, n=5000, seed=7):
    rng = np.random.default_rng(seed)
    r = np.zeros(n)
    s2 = w / (1 - a - b)
    for t in range(1, n):
        z = rng.standard_normal()
        s2 = w + a * r[t-1]**2 + g * r[t-1]**2 * (r[t-1] < 0) + b * s2
        r[t] = np.sqrt(s2) * z
    return r, (w, a, b, g)


# ---------------------------------------------------------------- 正控

def test_garch_recovers_known_params():
    r, truth = _sim()
    fit = fit_garch(r)
    assert fit.converged
    # 门 (a)：参数相对误差 < 20%
    for k, v in zip(("w", "a", "b"), truth[:3]):
        assert abs(fit.params[k] - v) / v < 0.20, (k, fit.params[k], v)
    # 门 (b)：LL 不劣于真实参数下的 LL − 1e-3（同一递归/同一常数口径）
    ll_true = garch_loglik(r, {"w": truth[0], "a": truth[1], "b": truth[2]})
    assert fit.ll >= ll_true - 1e-3


def test_gjr_finds_asymmetry():
    r, truth = _sim(a=0.02, g=0.10, b=0.88)
    fit = fit_garch(r, gjr=True)
    assert fit.converged
    assert abs(fit.params["g"] - 0.10) / 0.10 < 0.30


def test_degenerate_series_not_converged():
    with pytest.warns(RuntimeWarning):       # 除零由 numpy 发出，不吞掉
        fit = fit_garch(np.zeros(500))       # 无波动 → 不可识别
    assert fit.converged is False


# ---------------------------------------------------------------- M0 / M1

def test_m0_matches_sample_std_and_ignores_future():
    past = np.array([0.01, -0.02, 0.03, -0.01, 0.02, -0.03, 0.015, -0.005])
    y = np.r_[np.zeros(2), past, np.full(50, 5.0)]          # 未来被污染
    i = 2 + len(past)
    expect = float(np.std(past, ddof=1))                      # 均值已减，ddof=1
    assert sigma_m0(y, i, window=len(past)) == pytest.approx(expect, rel=1e-12)
    y2 = y.copy(); y2[i:] = 1.0                               # 未来再改一次
    assert sigma_m0(y2, i, window=len(past)) == pytest.approx(expect, rel=1e-12)
    # 常数窗的样本标准差是 0（不是 RMS）；本实现必须跟 spec §4.2 一致
    assert sigma_m0(np.full(20, 0.01), 10) == pytest.approx(0.0, abs=1e-15)


def test_m1_uses_only_past():
    past = np.array([0.01, -0.02, 0.03, -0.01, 0.02, -0.03, 0.015, -0.005])
    y = np.r_[past, np.full(50, 5.0)]
    i = len(past)
    s = sigma_m1(y, i)
    y2 = y.copy(); y2[i:] = 1.0                               # 未来污染不改变结果
    assert sigma_m1(y2, i) == pytest.approx(s, rel=1e-12)


def test_m1_constant_renormalised_before_warmup():
    # 常数窗：预热前权重归一化 → sigma 恰为常数本身；预热后权重和为
    # 1-λ^300 ≈ 1-9.3e-9（spec 不重归一化），故容差 rel=1e-7。
    assert sigma_m1(np.full(300, 0.01), 300) == pytest.approx(0.01, rel=1e-7)
    assert sigma_m1(np.full(300, 0.01), 8) == pytest.approx(0.01, rel=1e-9)


# ---------------------------------------------------------------- M2 / M3

def test_m2_percent_scaling():
    # 裁决 3：GARCH 在百分比收益上拟合，返回 σ 必须除回 100。
    # 该模拟序列无条件方差 = 0.02/(1-0.08-0.90) = 1.0（百分比单位）→ 原始 σ ≈ 0.01
    r_pct, _ = _sim()
    y = r_pct / 100.0
    sigma, fit = sigma_m2_or_m3(y, y[-1], gjr=False)
    assert fit.converged
    assert 0.005 < sigma < 0.02, sigma        # ~0.01，不是 ~1.0


def test_m2_or_m3_ignores_forecast_day_return():
    # 无泄漏：预测训练段之后第一日的 σ 只能来自 y_train（一步预测）；
    # y_forecast_next 不得进入计算（防前视）。
    r_pct, _ = _sim(n=1500)
    y = r_pct / 100.0
    s1, fit1 = sigma_m2_or_m3(y, 0.0, gjr=False)
    s2, fit2 = sigma_m2_or_m3(y, 123.0, gjr=False)
    assert fit1.converged and fit2.converged
    assert s1 == s2


def test_garch_sigma_path_shape_and_positive():
    r_pct, _ = _sim(n=800)
    fit = fit_garch(r_pct)
    assert fit.converged
    path = garch_sigma_path(r_pct, fit.params, gjr=False)
    assert path.shape == r_pct.shape
    assert np.all(path > 0)

def test_one_step_forecast_reacts_to_final_shock():
    """单位回归测试：一步预测必须吃到最后一日冲击（百分数尺度）。

    若误把原始收益(0.05)代进 ARCH 项，sigma_next 会退化成平滑滤波值，
    -5% 收尾的 GJR 预测不会显著高于对称 GARCH。"""
    from research.scales import garch_next_sigma_pct  # noqa: F401
    rng = np.random.default_rng(11)
    r = rng.normal(0, 0.01, 1200)
    s_sym_flat, _ = sigma_m2_or_m3(r, None, False)
    r[-1] = -0.05
    s_sym, _ = sigma_m2_or_m3(r, None, False)
    s_gjr, fit = sigma_m2_or_m3(r, None, True)
    assert fit.converged
    assert s_sym / s_sym_flat > 1.05          # 大冲击必须抬高下一步 sigma
    assert s_gjr / s_sym > 1.05               # GJR 杠杆项额外抬高
    assert 0.005 < s_gjr < 0.10               # 仍在原始收益量级
