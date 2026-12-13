"""判决（spec §4.5 / §4.5b）：top-1 臂、stationary block bootstrap CI、门禁。"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np


def block_bootstrap_ci(d: np.ndarray, block_mean: int = 20, n: int = 10000,
                       seed: int = 20261213) -> tuple[float, float]:
    """Stationary bootstrap（geometric block length, mean=block_mean）的 2.5/97.5 分位。"""
    d = np.asarray(d, dtype=float)
    d = d[np.isfinite(d)]
    m = len(d)
    if m == 0:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    p = 1.0 / block_mean
    out = np.empty(n)
    for b in range(n):
        idxs = np.empty(m, dtype=np.int64)
        i = rng.integers(m)
        for t in range(m):
            if t > 0 and rng.random() < p:
                i = rng.integers(m)
            else:
                i = (i + 1) % m if t > 0 else i
            idxs[t] = i
        out[b] = d[idxs].mean()
    return (float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5)))


def evaluate(conn, run_id: str, prereg: dict, track: str = "SCALE") -> dict:
    """判决的纯重算：不写库、不 commit（独立 verifier 复用此入口）。

    均值/差值/逐窗统计只计 in_test_window=1 的行；DIRECTION 校准、
    missing_frac 与 tested 分母保持原口径不变。
    """
    arms = prereg["arms_scale"] if track == "SCALE" else prereg["arms_direction"]
    base = "M0" if track == "SCALE" else "BASE"
    col = "qlike" if track == "SCALE" else "brier"
    means = {}
    for a in arms:
        v = conn.execute(f"SELECT AVG({col}) FROM walkforward_pred WHERE track=? "
                         "AND run_id=? AND arm=? AND in_test_window=1",
                         (track, run_id, a)).fetchone()[0]
        if v is not None:
            means[a] = v
    if not means:
        raise RuntimeError(f"no predictions for track={track} run_id={run_id}")
    ranked = sorted(means, key=lambda a: (means[a], a))
    if len(ranked) < 2:
        raise RuntimeError(f"need >=2 arms with predictions (base={base}), got {ranked}")
    top = ranked[0] if ranked[0] != base else ranked[1]
    rows = conn.execute(
        f"SELECT p.target_date, p.{col}-q.{col} FROM walkforward_pred p JOIN walkforward_pred q "
        "ON p.track=q.track AND p.run_id=q.run_id AND p.target_date=q.target_date AND q.arm=? "
        "WHERE p.track=? AND p.run_id=? AND p.arm=? "
        "AND p.in_test_window=1 AND q.in_test_window=1 ORDER BY p.target_date",
        (base, track, run_id, top)).fetchall()
    d = np.array([r[1] for r in rows], dtype=float)
    lo, hi = block_bootstrap_ci(d, prereg["bootstrap"]["block_mean"],
                               prereg["bootstrap"]["n"], prereg["bootstrap"]["seed"])
    per_window = {}
    for w in prereg["windows"]:
        sub = [r[1] for r in rows if w["test_start"] <= r[0] <= w["test_end"]]
        if sub:
            per_window[w["window_id"]] = float(np.mean(sub))
    win_rate = (float(np.mean([v < 0 for v in per_window.values()]))
                if per_window else 0.0)
    by_year = {}
    for r in rows:
        by_year.setdefault(r[0][:4], []).append(r[1])
    years = {k: float(np.mean(v)) for k, v in sorted(by_year.items())}

    calib = None
    if track == "DIRECTION":
        rows2 = conn.execute(
            "SELECT p_up, realized_return FROM walkforward_pred WHERE track='DIRECTION'"
            " AND run_id=? AND arm=? ORDER BY target_date", (run_id, top)).fetchall()
        ps = np.array([r[0] for r in rows2], dtype=float)
        ys = (np.array([r[1] for r in rows2], dtype=float) > 0).astype(float)
        if len(ps) > 10 and 0 < ps.mean() < 1:
            eps = 1e-6
            logit = np.log(np.clip(ps, eps, 1 - eps) /
                           (1 - np.clip(ps, eps, 1 - eps)))
            A = np.vstack([np.ones_like(logit), logit]).T
            try:
                beta, *_ = np.linalg.lstsq(A, ys, rcond=None)
                calib = float(beta[1])
            except np.linalg.LinAlgError:
                calib = None

    missing = [y for y, s in prereg["calendar_years"].items() if s != "OFFICIAL"]
    tested = conn.execute("SELECT COUNT(*) FROM walkforward_pred WHERE track=? AND run_id=?",
                          (track, run_id)).fetchone()[0]
    missing_frac = 0.0
    if missing:
        q = "SELECT COUNT(*) FROM walkforward_pred WHERE track=? AND run_id=? AND (" + \
            " OR ".join("target_date LIKE ?" for _ in missing) + ")"
        k = conn.execute(q, (track, run_id, *[f"{y}-%" for y in missing])).fetchone()[0]
        missing_frac = k / tested if tested else 0.0

    gate = prereg["gate"]
    if gate.get("mean_lt_zero") is not True or gate.get("ci95_upper_lt_zero") is not True:
        raise SystemExit("prereg gate must declare mean_lt_zero=true and "
                         "ci95_upper_lt_zero=true")
    meets = (float(np.mean(d)) < 0 and hi < 0 and win_rate >= gate["window_win_rate"])
    if track == "DIRECTION":
        lo_s, hi_s = gate["direction_calibration_slope"]
        meets = meets and calib is not None and lo_s <= calib <= hi_s
    if missing_frac > prereg["failure_rule"]["insufficient_evidence_missing_year_frac"]:
        verdict = "INSUFFICIENT_EVIDENCE"
    elif meets:
        verdict = "GAIN"
    else:
        verdict = "NO_GAIN"
    n = conn.execute("SELECT COUNT(*) FROM walkforward_pred WHERE track=? AND run_id=? "
                     "AND in_test_window=1", (track, run_id)).fetchone()[0]
    rec = {"verdict": verdict, "top_arm": top, "primary_diff": float(np.mean(d)),
           "ci_lo": lo, "ci_hi": hi,
           "eras_json": json.dumps({"per_window": per_window, "per_year": years,
                                    "win_rate": win_rate,
                                    "calibration_slope": calib}, ensure_ascii=False),
           "calibration_slope": calib,
           "means": means, "per_window": per_window, "win_rate": win_rate, "n": n}
    return rec


def decide(conn, run_id: str, prereg: dict, track: str = "SCALE") -> dict:
    """evaluate + 单次 verdict 行写入（PK 防双写；触发器禁 UPDATE/DELETE）。"""
    rec = evaluate(conn, run_id, prereg, track)
    conn.execute(
        "INSERT INTO verdict VALUES (?,?,?,?,?,?,?,?,?,?)",
        (track, run_id, prereg["prereg_sha256"], rec["verdict"], rec["top_arm"],
         rec["primary_diff"], rec["ci_lo"], rec["ci_hi"], rec["eras_json"],
         datetime.now(timezone.utc).isoformat(timespec="seconds")))
    conn.commit()
    return rec
