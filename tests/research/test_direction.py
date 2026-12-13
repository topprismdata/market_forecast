from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from research.direction import (  # noqa: E402
    N_FEATURES, features, fit_logit, history_up_rate, predict,
)


def test_features_use_only_past():
    c = np.r_[np.linspace(100, 200, 300), np.full(50, 999.0)]
    f = features(c, 300)
    c2 = c.copy()
    c2[300:] = 1.0
    assert np.allclose(f, features(c2, 300))


def test_features_length_and_finiteness():
    f = features(np.linspace(100, 200, 400), 300)
    assert f.shape == (N_FEATURES,) and np.all(np.isfinite(f))


def test_logit_recovers_separable_signal():
    rng = np.random.default_rng(3)
    X = rng.normal(size=(4000, 8))
    y = (X[:, 0] + 0.5 * rng.normal(size=4000) > 0).astype(float)
    fit = fit_logit(X, y)
    assert fit["converged"] and fit["w"][0] > 0.5
    p = predict(fit, X)
    assert p.shape == (4000,) and np.all((p > 0) & (p < 1))


def test_history_up_rate_warmup():
    assert history_up_rate(np.linspace(1, 2, 30), 10) is None
    assert 0.0 <= history_up_rate(np.linspace(1, 2, 300), 250) <= 1.0
    # 单调上涨 → 全部为正收益
    assert history_up_rate(np.linspace(1, 2, 300), 250) == 1.0


def test_history_up_rate_ignores_future():
    c = np.linspace(1, 2, 300)
    c2 = c.copy()
    c2[250:] = c2[250:] * 0 + 1e6
    assert history_up_rate(c, 250) == history_up_rate(c2, 250)


def test_history_up_rate_min_obs():
    # i=20 → 19 个日收益 < 默认 min_obs=20 → None；i=21 → 20 个 → 有值
    c = np.linspace(1, 2, 30)
    assert history_up_rate(c, 20) is None
    assert history_up_rate(c, 21) == 1.0
    # 自定义 min_obs=50：i=50 → 49 个收益 → None
    assert history_up_rate(c, 50, min_obs=50) is None


def test_features_constant_prices_raise():
    """常数价 → 收益恒 0 → log(s60)=-inf → 非有限特征必须抛错而非静默。"""
    c = np.full(300, 100.0)
    with pytest.raises(ValueError, match="non-finite"):
        features(c, 300)


def test_features_need_warmup():
    with pytest.raises(ValueError, match="i >= 201"):
        features(np.linspace(100, 200, 400), 200)
