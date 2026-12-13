"""方向轨（spec §4.5b）：8 特征 + L2 逻辑回归，全部只用 <= E(T) 的收盘。

泄漏口径：features/history_up_rate 内部只对 closes[:i] 做差分，绝不对全序列
np.diff 后切片（后者会把未来收益带进来）。
"""
from __future__ import annotations

import numpy as np

N_FEATURES = 8


def _logret(closes: np.ndarray, i: int) -> np.ndarray:
    c = np.asarray(closes[:i], dtype=float)
    return np.diff(np.log(c))


def features(closes: np.ndarray, i: int) -> np.ndarray:
    """第 i 个交易日（0 基、以 closes[i] 为 T）收盘后可用的 8 个特征。

    需要 i >= 201（200 日均线 + 1 日收益）。返回顺序固定，照抄 spec §4.5b。
    """
    if i < 201:
        raise ValueError(f"features need i >= 201, got {i}")
    r = _logret(closes, i)          # 长度 i-1，索引 -1 即 r_{T-1}
    s5 = float(np.std(r[-5:], ddof=1))
    s60 = float(np.std(r[-60:], ddof=1))
    s20 = float(np.std(r[-20:], ddof=1))
    r5 = float(np.sum(r[-5:]))
    r21 = float(np.sum(r[-21:]))
    m = r[-21:]
    m3 = float(np.mean((m - m.mean()) ** 3))
    m2 = float(np.mean((m - m.mean()) ** 2))
    skew = m3 / m2 ** 1.5 if m2 > 0 else 0.0
    ma200 = float(np.mean(closes[i - 200:i]))
    with np.errstate(divide="ignore", invalid="ignore"):
        f = np.array([
            r[-1],
            r5,
            r21,
            np.sign(r5) * s20,
            np.log(s60),
            np.log(s5 / s60) if s60 > 0 and s5 > 0 else 0.0,
            1.0 if closes[i - 1] > ma200 else 0.0,
            skew,
        ], dtype=float)
    bad = np.flatnonzero(~np.isfinite(f))
    if bad.size:
        raise ValueError(
            f"features produced non-finite values at indices {bad.tolist()}")
    return f


def history_up_rate(closes: np.ndarray, i: int, window: int = 250,
                    min_obs: int = 20) -> float | None:
    """截至 T-1 的历史上涨比例：最近 min(window, 全部) 个日收益。不足 min_obs 个返回 None。"""
    r = _logret(closes, i)
    if len(r) < min_obs:
        return None
    r = r[-window:] if len(r) > window else r      # 热身期扩张窗口
    return float(np.mean(r > 0))


def fit_logit(X: np.ndarray, y: np.ndarray, lam: float = 1.0,
              max_iter: int = 100, tol: float = 1e-8) -> dict:
    """L2 逻辑回归（截距不罚），IRLS/Newton。y ∈ {0,1}。"""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    n, p = X.shape
    Xb = np.hstack([np.ones((n, 1)), X])
    pen = np.full(p + 1, lam)
    pen[0] = 0.0
    w = np.zeros(p + 1)
    converged = False
    it = 0
    for it in range(1, max_iter + 1):
        eta = Xb @ w
        eta = np.clip(eta, -30.0, 30.0)
        phat = 1.0 / (1.0 + np.exp(-eta))
        grad = Xb.T @ (phat - y) + pen * w
        W = phat * (1.0 - phat)
        H = (Xb * W[:, None]).T @ Xb + np.diag(pen) + 1e-10 * np.eye(p + 1)
        try:
            step = np.linalg.solve(H, grad)
        except np.linalg.LinAlgError:
            break
        w_new = w - step
        if np.max(np.abs(w_new - w)) < tol:
            w = w_new
            converged = True
            break
        w = w_new
    return {"w": w[1:].copy(), "b": float(w[0]), "converged": converged, "n_iter": it}


def predict(fit: dict, X: np.ndarray) -> np.ndarray:
    eta = np.asarray(X, dtype=float) @ fit["w"] + fit["b"]
    return 1.0 / (1.0 + np.exp(-np.clip(eta, -30.0, 30.0)))
