"""四臂条件尺度估计器（spec 2026-12-13 §4.2–4.3）。

- M0：60 日滚动样本标准差（均值已减、ddof=1）。
- M1：EWMA λ=0.94；前 250 观测缺项权重归一化。
- M2：GARCH(1,1)，自实现 Gaussian QMLE + Nelder–Mead（无 scipy/arch）。
- M3：GJR-GARCH(1,1)（负收益项 γ）。

尺度约定（裁决 3，API 边界）：fit_garch / garch_sigma_path 在**百分比收益**
（100·Y）上拟合以保证数值稳定；面向原始收益的入口 sigma_m2_or_m3 在内部
×100 拟合、最后 ÷100 返回。调用方拿到的 σ 始终是原始收益单位。

方差递归为纯 Python 循环（spec §4.3：保确定性，不用 numpy 向量化）；
所有随机性只可能来自输入，模块本身完全确定（固定初始单纯形）。
"""
from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

# ------------------------------------------------------------------ 常量（spec §4.3 冻结）

_MAX_ITER = 2000          # Nelder–Mead 迭代上限
_SIMPLEX_TOL = 1e-8       # 收敛判据：单纯形尺寸 < 1e-8
_SEED_WINDOW = 30         # 递归种子：前 30 观测的样本方差
_ALPHAS = (1.0, 2.0, 0.5) # NM 反射/扩张/收缩系数（Lagarias 标准配方）


class FitResult(NamedTuple):
    params: dict          # {"w", "a", "b"} 或 {"w", "a", "b", "g"}（原始单位=百分比收益²）
    converged: bool
    n_iter: int           # Nelder–Mead 主循环迭代数
    ll: float             # 高斯 QMLE 对数似然（丢弃常数项）；不收敛时可为 -inf
    message: str


# ------------------------------------------------------------------ M0 / M1

def sigma_m0(y: np.ndarray, i: int, window: int = 60) -> float:
    """M0：y[i-window:i] 的样本标准差（均值已减、ddof=1；spec §4.2）。

    只读 y[:i]；常数窗返回 0.0（不是零均值 RMS）。
    调用方保证 i >= window（walk-forward 起点 ≥ 253 > 60）。
    """
    past = np.asarray(y, dtype=float)[i - window:i]
    return float(np.std(past, ddof=1))


def sigma_m1(y: np.ndarray, i: int, lam: float = 0.94, warmup: int = 250) -> float:
    """M1：EWMA λ；s² = (1-λ)·Σ λ^j·Y²_{T-1-j}，只用 y[:i]。

    观测数不足 warmup 时缺项权重归一化（除以所用权重之和）。
    """
    hist = np.asarray(y, dtype=float)[:i]
    n = hist.size
    if n == 0:
        raise ValueError("sigma_m1 needs at least one observation")
    # 权重 λ^j，j = 0 对应最近观测
    w = lam ** np.arange(n - 1, -1, -1, dtype=float)
    s2 = float(np.dot(w, hist * hist))
    if n < warmup:
        s2 /= float(w.sum())
    else:
        s2 *= (1.0 - lam)
    return math.sqrt(s2)


# ------------------------------------------------------------------ GARCH 内核

def _unpack(params: dict, gjr: bool):
    omega = float(params["w"])
    alpha = float(params["a"])
    beta = float(params["b"])
    gamma = float(params.get("g", 0.0)) if gjr else 0.0
    if omega <= 0.0 or alpha < 0.0 or beta < 0.0 or gamma < 0.0:
        raise ValueError(f"invalid GARCH params: {params}")
    pers = alpha + beta + (0.5 * gamma if gjr else 0.0)
    if pers >= 1.0:
        raise ValueError(f"non-stationary params: {params}")
    return omega, alpha, beta, gamma


def _seed_sigma2(r: np.ndarray, omega: float, alpha: float, beta: float,
                 gamma_half: float) -> float:
    """递归种子（裁决 4）：前 30 观测的样本方差；非正时用无条件方差
    ω/(1−α−γ/2−β)（若为正），否则 0（退化输入，让 numpy 警告自然暴露）。"""
    seed = float(np.var(r[:_SEED_WINDOW]))
    if seed > 0.0:
        return seed
    stat = omega / (1.0 - alpha - beta - gamma_half)
    return stat if stat > 0.0 else 0.0


def _neg_loglik(r: np.ndarray, x, gjr: bool) -> float:
    """负高斯 QMLE（常数项丢弃，spec §4.3）。越界 → +inf（惩罚，不抛错）。

    x = (log ω, α, β[, γ])。递归用 Python 循环（确定性）；求和向量化仅做
    数值汇总，递归本身不向量化。零方差输入会产生 0/0 与 log(0)，
    RuntimeWarning 由 numpy 自然发出（不吞），结果为 nan → 映射为 +inf。
    """
    log_omega, alpha, beta = x[0], x[1], x[2]
    gamma = x[3] if gjr else 0.0
    if alpha < 0.0 or beta < 0.0 or gamma < 0.0:
        return math.inf
    pers = alpha + beta + (0.5 * gamma if gjr else 0.0)
    if pers >= 1.0:
        return math.inf
    omega = math.exp(log_omega)          # log ω = -inf（退化初值）→ ω = 0
    n = r.size
    if n < 2:
        return math.inf

    r_list = r.tolist()
    y2 = [v * v for v in r_list]
    seed = _seed_sigma2(r, omega, alpha, beta, 0.5 * gamma if gjr else 0.0)

    s2 = [0.0] * n
    s2[0] = seed
    cur = seed
    for t in range(1, n):
        prev = r_list[t - 1]
        cur = omega + alpha * y2[t - 1] + beta * cur
        if gjr and prev < 0.0:
            cur += gamma * y2[t - 1]
        s2[t] = cur

    arr = np.asarray(s2)
    terms = np.log(arr[1:]) + np.asarray(y2)[1:] / arr[1:]
    total = float(np.sum(terms))
    if not math.isfinite(total):
        return math.inf
    return 0.5 * total


def garch_loglik(returns_pct: np.ndarray, params: dict, gjr: bool = False) -> float:
    """给定参数的高斯 QMLE 对数似然（丢弃常数项），与拟合用同一递归。"""
    omega, alpha, beta, gamma = _unpack(params, gjr)
    x = (math.log(omega), alpha, beta) + ((gamma,) if gjr else ())
    return -_neg_loglik(np.asarray(returns_pct, dtype=float), x, gjr)


def garch_sigma_path(returns_pct: np.ndarray, params: dict, gjr: bool = False) -> np.ndarray:
    """与输入等长的条件标准差路径（百分比收益单位）。

    σ²_0 = 种子（见 _seed_sigma2），σ²_t 由 t ≥ 1 的递归给出。
    """
    omega, alpha, beta, gamma = _unpack(params, gjr)
    r = np.asarray(returns_pct, dtype=float)
    n = r.size
    r_list = r.tolist()
    y2 = [v * v for v in r_list]
    seed = _seed_sigma2(r, omega, alpha, beta, 0.5 * gamma if gjr else 0.0)

    out = np.empty(n)
    out[0] = math.sqrt(seed)
    cur = seed
    for t in range(1, n):
        prev = r_list[t - 1]
        cur = omega + alpha * y2[t - 1] + beta * cur
        if gjr and prev < 0.0:
            cur += gamma * y2[t - 1]
        out[t] = math.sqrt(cur)
    return out


# ------------------------------------------------------------------ Nelder–Mead（自实现）

def _nelder_mead(f, p0, steps, max_iter: int = _MAX_ITER,
                 tol: float = _SIMPLEX_TOL):
    """标准 NM（反射/扩张/双路收缩/收缩全单纯形），固定初始单纯形 → 确定。

    返回 (best_x, best_f, converged, n_iter)。n_iter = 主循环迭代数；
    初始评估全为 +inf（退化输入）时提前返回 converged=False。
    """
    d = len(p0)
    simplex = [list(p0)]
    for k in range(d):
        v = list(p0)
        v[k] += steps[k]
        simplex.append(v)
    fs = [f(v) for v in simplex]

    if not math.isfinite(fs[0]):
        # 退化输入：初始似然非有限（如全零序列的 0/0），不可识别
        return simplex[0], fs[0], False, 0

    for n_iter in range(1, max_iter + 1):
        order = sorted(range(d + 1), key=lambda i: fs[i])
        best, second, worst = order[0], order[1], order[-1]
        spread = max(
            abs(simplex[i][j] - simplex[best][j])
            for i in range(d + 1) for j in range(d)
        )
        if spread < tol:
            return simplex[best], fs[best], True, n_iter

        xbar = [
            sum(simplex[i][j] for i in order[:-1]) / d for j in range(d)
        ]
        # 反射
        xr = [xbar[j] + _ALPHAS[0] * (xbar[j] - simplex[worst][j]) for j in range(d)]
        fr = f(xr)
        if fr < fs[best]:
            # 扩张
            xe = [xbar[j] + _ALPHAS[1] * (xbar[j] - simplex[worst][j]) for j in range(d)]
            fe = f(xe)
            if fe < fr:
                simplex[worst], fs[worst] = xe, fe
            else:
                simplex[worst], fs[worst] = xr, fr
        elif fr < fs[second]:
            simplex[worst], fs[worst] = xr, fr
        else:
            # 收缩：fr < f(worst) → 外侧；否则内侧
            if fr < fs[worst]:
                xc = [
                    simplex[worst][j] + _ALPHAS[2] * (xbar[j] - simplex[worst][j])
                    for j in range(d)
                ]
            else:
                xc = [
                    xbar[j] + _ALPHAS[2] * (simplex[worst][j] - xbar[j])
                    for j in range(d)
                ]
            fc = f(xc)
            if fc < fs[worst] or fc < fr:
                simplex[worst], fs[worst] = xc, fc
            else:
                # 向最优点收缩全单纯形
                for i in range(d + 1):
                    if i != best:
                        simplex[i] = [
                            simplex[best][j] + 0.5 * (simplex[i][j] - simplex[best][j])
                            for j in range(d)
                        ]
                        fs[i] = f(simplex[i])
    return simplex[best], fs[best], False, max_iter


# ------------------------------------------------------------------ M2 / M3 拟合入口

def fit_garch(returns_pct: np.ndarray, gjr: bool = False) -> FitResult:
    """GARCH(1,1)（gjr=False）或 GJR-GARCH(1,1)（gjr=True）的 QMLE 拟合。

    输入为**百分比收益**（100·Y）。参数变换 ω=exp(ω̃)；约束 α,β,γ ≥ 0 且
    α+β<1（GJR：α+γ/2+β<1），越界 → 目标函数 +inf。初值
    (0.01·mean(Y²), 0.08, 0.90[, 0.02])，NM 上限 2000 次迭代，
    单纯形尺寸 < 1e-8 判收敛。全退化输入（如全零）→ converged=False，
    numpy RuntimeWarning 自然暴露（不抑制）。
    """
    r = np.asarray(returns_pct, dtype=float)
    if r.ndim != 1 or r.size == 0:
        raise ValueError("returns_pct must be a non-empty 1-D array")

    w0 = 0.01 * float(np.mean(r * r))
    log_w0 = float(np.log(w0))     # 全零序列：log(0) → RuntimeWarning + -inf
    p0 = [log_w0, 0.08, 0.90] + ([0.02] if gjr else [])
    # 固定初始单纯形步长：全部顶点保持可行（α+β<1 / α+γ/2+β<1）
    steps = [0.5, -0.03, -0.02] + ([0.01] if gjr else [])

    f = lambda x: _neg_loglik(r, x, gjr)
    best_x, best_f, converged, n_iter = _nelder_mead(f, p0, steps)

    params = {"w": math.exp(best_x[0]), "a": best_x[1], "b": best_x[2]}
    if gjr:
        params["g"] = best_x[3]
    ll = -best_f if math.isfinite(best_f) else -math.inf

    if not converged and not math.isfinite(best_f):
        message = "degenerate input: no finite likelihood"
    elif converged:
        message = "converged"
    else:
        message = f"max iterations ({_MAX_ITER}) reached"
    return FitResult(params=params, converged=converged, n_iter=n_iter,
                     ll=ll, message=message)


def sigma_m2_or_m3(y_train: np.ndarray, y_forecast_next, gjr: bool) -> tuple:
    """M2（gjr=False）/ M3（gjr=True）：预测训练段之后第一日的 σ（原始收益单位）。

    y_train 为原始收益；内部 ×100 转百分比收益拟合 GARCH，最后 ÷100 返回
    （裁决 3 的 API 边界）。一步预测 σ 只由 y_train 的递归末端给出；
    y_forecast_next 保留在签名中以对齐 walk-forward 调用序列，但**绝不**
    进入计算（防前视——改变它不改变返回值）。

    不收敛/退化 → 按预注册规则回退 M0 的 σ̂（spec §4.3），并在 FitResult
    里保留 converged=False 供调用方记录。返回 (sigma, FitResult)。
    """
    y = np.asarray(y_train, dtype=float)
    fit = fit_garch(100.0 * y, gjr=gjr)
    if not fit.converged:
        return sigma_m0(y, y.size), fit
    s_pct = garch_next_sigma_pct(100.0 * y, fit.params, gjr=gjr)
    return s_pct / 100.0, fit


def garch_next_sigma_pct(returns_pct: np.ndarray, params: dict,
                         gjr: bool = False) -> float:
    """一步超前条件标准差（百分比收益单位）。

    单位铁律：`params` 与 `returns_pct` 都是百分数，ARCH/GJR 项必须用
    `(100*y)^2` 量级——若误用原始收益（0.01 量级），冲击项会被压小 10^4，
    预测退化成平滑的滤波值。
    """
    r = np.asarray(returns_pct, dtype=float)
    path = garch_sigma_path(r, params, gjr=gjr)
    omega, alpha, beta = params["w"], params["a"], params["b"]
    gamma = params.get("g", 0.0) if gjr else 0.0
    last = float(r[-1])
    s2_next = omega + alpha * last * last + beta * path[-1] ** 2
    if gjr and last < 0.0:
        s2_next += gamma * last * last
    return math.sqrt(s2_next)