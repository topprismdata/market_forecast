"""Walk-forward 运行器（spec §4.4）+ 判决（§4.5 / §4.5b）。

防前视铁律：估计器只看 `bars_raw` 中 target_date 之前（严格小于）的行。
收益从 close 逐日算出后按「可用下标」切片，绝不对全序列生成特征后回取。
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from research import scales  # noqa: E402
from research.db import open_research  # noqa: E402
from research.direction import features, fit_logit, history_up_rate, predict  # noqa: E402


def _sim_garch(w=0.02, a=0.08, b=0.90, g=0.0, n=5000, seed=7):
    rng = np.random.default_rng(seed)
    r = np.zeros(n)
    s2 = w / (1 - a - b - 0.5 * g)
    for t in range(1, n):
        z = rng.standard_normal()
        s2 = w + a * r[t - 1] ** 2 + g * r[t - 1] ** 2 * (r[t - 1] < 0) + b * s2
        r[t] = math.sqrt(s2) * z
    return r


def positive_control() -> None:
    """spec §4.3 门：正控不过，M2/M3 不许进入评估（SystemExit，不写任何预测）。"""
    r = _sim_garch()
    fit = scales.fit_garch(r)
    truth = {"w": 0.02, "a": 0.08, "b": 0.90}
    if not fit.converged:
        raise SystemExit("positive control failed: GARCH(1,1) did not converge")
    for k, v in truth.items():
        err = abs(fit.params[k] - v) / v
        if err >= 0.20:
            raise SystemExit(f"positive control failed: {k} rel err {err:.3f} >= 0.20")
    ll_fit = scales.garch_loglik(r, fit.params)
    ll_true = scales.garch_loglik(r, truth)
    if ll_fit < ll_true - 1e-3:
        raise SystemExit(f"positive control failed: LL {ll_fit:.4f} < LL(true) {ll_true:.4f} - 1e-3")
    r2 = _sim_garch(a=0.02, g=0.10, b=0.88)
    f2 = scales.fit_garch(r2, gjr=True)
    if not f2.converged or abs(f2.params["g"] - 0.10) / 0.10 >= 0.30:
        raise SystemExit("positive control failed: GJR gamma not recovered within 30%")


def load_closes(conn):
    rows = conn.execute(
        "SELECT session_date, c FROM bars_raw WHERE asset_id='SPY' ORDER BY session_date"
    ).fetchall()
    dates = [r[0] for r in rows]
    closes = np.array([r[1] for r in rows], dtype=float)
    return dates, closes


def _idx_of(idx: dict, w: dict, key: str) -> int:
    """窗口边界键解析：prereg 缺键或日期不在 bars 里 → SystemExit（含 window_id+key+日期）。"""
    if key not in w:
        raise SystemExit(f"window {w.get('window_id')}: prereg window missing key {key!r}")
    d = w[key]
    if d not in idx:
        raise SystemExit(f"window {w.get('window_id')}: {key}={d} not found in bars_raw")
    return idx[d]


def _check_sourced(conn) -> None:
    """M4 日历门：bars_raw 覆盖的每个年都须有官方日历取证年，
    且该年 bars 会话日必须 ⊆ 该年 session_calendar_sourced 会话集。"""
    bar_dates = [r[0] for r in conn.execute(
        "SELECT DISTINCT session_date FROM bars_raw WHERE asset_id='SPY' ORDER BY session_date")]
    by_year: dict[int, list[str]] = {}
    for d in bar_dates:
        by_year.setdefault(int(d[:4]), []).append(d)
    sourced: dict[int, set] = {}
    for y, ds in conn.execute(
            "SELECT year, session_date FROM session_calendar_sourced WHERE asset_id='SPY'"):
        sourced.setdefault(int(y), set()).add(ds)
    problems = []
    for y in sorted(by_year):
        if y not in sourced:
            problems.append(f"year {y}: no sourced official calendar "
                            f"({len(by_year[y])} bar dates, {by_year[y][0]}..{by_year[y][-1]})")
            continue
        missing = [d for d in by_year[y] if d not in sourced[y]]
        if missing:
            problems.append(f"year {y}: {len(missing)} bar dates missing from sourced sessions "
                            f"(e.g. {missing[:5]})")
    if problems:
        raise SystemExit("M4 calendar gate failed:\n  " + "\n  ".join(problems))


def run(conn, prereg: dict, run_id: str, *, skip_positive_control: bool = False) -> dict:
    _check_sourced(conn)
    if not skip_positive_control:
        positive_control()
    dates, closes = load_closes(conn)
    idx = {d: i for i, d in enumerate(dates)}
    y = np.zeros(len(closes))
    y[1:] = closes[1:] / closes[:-1] - 1.0
    arms = prereg["arms_scale"]
    sm = prereg["scale_model"]
    for w in prereg["windows"]:
        ts, te = _idx_of(idx, w, "train_start"), _idx_of(idx, w, "train_end")
        ss, se = _idx_of(idx, w, "test_start"), _idx_of(idx, w, "test_end")
        assert te + 1 == ss, (w, te, ss)
        train_y = y[ts:te + 1]
        fits = {}
        for arm in ("M2", "M3"):
            gjr = arm == "M3"
            _, fit = scales.sigma_m2_or_m3(train_y, None, gjr)
            fits[arm] = fit
            conn.execute(
                "INSERT INTO walkforward_fit VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ("SCALE", run_id, arm, w["window_id"], w["train_start"], w["train_end"],
                 w["test_start"], w["test_end"], json.dumps(fit.params),
                 1 if fit.converged else 0, fit.n_iter, fit.ll, fit.message))
        for i in range(ss, se + 1):
            target = y[i]
            for arm in arms:
                if arm == "M0":
                    s = scales.sigma_m0(y, i, window=sm["M0_window"])
                elif arm == "M1":
                    s = scales.sigma_m1(y, i, lam=sm["M1_lambda"], warmup=sm["M1_warmup"])
                else:
                    fit = fits[arm]
                    if not fit.converged:
                        print(f"WARNING: {arm} did not converge for window "
                              f"{w['window_id']}; falling back to M0 for target {dates[i]}",
                              file=sys.stderr)
                        s = scales.sigma_m0(y, i, window=sm["M0_window"])
                    else:
                        gjr = arm == "M3"
                        s = scales.garch_next_sigma_pct(
                            100.0 * y[:i], fit.params, gjr=gjr) / 100.0
                q = math.log(s * s) + target * target / (s * s)
                conn.execute(
                    "INSERT INTO walkforward_pred VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    ("SCALE", run_id, arm, dates[i], dates[i], s, q, None, None,
                     target, 1))
    conn.commit()
    return {"run_id": run_id, "track": "SCALE", **summarize(conn, run_id, prereg)}


def _mean_loss(conn, track, run_id, arm):
    col = "qlike" if track == "SCALE" else "brier"
    v = conn.execute(
        f"SELECT AVG({col}) FROM walkforward_pred WHERE track=? AND run_id=? AND arm=? "
        "AND in_test_window=1",
        (track, run_id, arm)).fetchone()[0]
    return v


def summarize(conn, run_id: str, prereg: dict, track: str = "SCALE") -> dict:
    arms = prereg["arms_scale"] if track == "SCALE" else prereg["arms_direction"]
    base = "M0" if track == "SCALE" else "BASE"
    means = {a: _mean_loss(conn, track, run_id, a) for a in arms}
    per_window = {}
    for w in prereg["windows"]:
        row = {}
        for a in arms:
            if a == base:
                continue
            col = "qlike" if track == "SCALE" else "brier"
            v = conn.execute(
                f"SELECT AVG(p.{col}-q.{col}) FROM walkforward_pred p JOIN walkforward_pred q "
                "ON p.track=q.track AND p.run_id=q.run_id AND p.target_date=q.target_date "
                "AND q.arm=? WHERE p.track=? AND p.run_id=? AND p.arm=? "
                "AND p.target_date BETWEEN ? AND ? "
                "AND p.in_test_window=1 AND q.in_test_window=1",
                (base, track, run_id, a, w["test_start"], w["test_end"])).fetchone()[0]
            if v is not None:
                row[a] = v
        per_window[w["window_id"]] = row
    return {"means": means, "per_window": per_window, "n": {
        a: conn.execute("SELECT COUNT(*) FROM walkforward_pred WHERE track=? AND run_id=? "
                        "AND arm=?", (track, run_id, a)).fetchone()[0] for a in arms}}


def run_direction(conn, prereg: dict, run_id: str) -> dict:
    _check_sourced(conn)
    dates, closes = load_closes(conn)
    idx = {d: i for i, d in enumerate(dates)}
    y = np.zeros(len(closes))
    y[1:] = closes[1:] / closes[:-1] - 1.0
    dm = prereg["direction_model"]
    for w in prereg["windows"]:
        ts, te = _idx_of(idx, w, "train_start"), _idx_of(idx, w, "train_end")
        ss, se = _idx_of(idx, w, "test_start"), _idx_of(idx, w, "test_end")
        Xtr = np.array([features(closes, i) for i in range(ts + 1, te + 1)])
        ytr = (y[ts + 1:te + 1] > 0).astype(float)
        mu, sd = Xtr.mean(axis=0), Xtr.std(axis=0)
        sd[sd == 0] = 1.0
        fit = fit_logit((Xtr - mu) / sd, ytr, lam=dm["l2_lambda"])
        conn.execute(
            "INSERT INTO walkforward_fit VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("DIRECTION", run_id, "LR8", w["window_id"], w["train_start"],
             w["train_end"], w["test_start"], w["test_end"], json.dumps(
                 {"w": fit["w"].tolist(), "b": fit["b"], "mu": mu.tolist(),
                  "sd": sd.tolist()}), 1 if fit["converged"] else 0,
             fit["n_iter"], None, ""))
        for i in range(ss, se + 1):
            base_p = history_up_rate(closes, i, window=dm["base_window"],
                                     min_obs=dm["base_min_obs"])
            if base_p is None:
                continue
            base_p = min(max(base_p, 1e-6), 1 - 1e-6)
            x = ((features(closes, i) - mu) / sd)[None, :]
            lr_p = float(predict(fit, x)[0]) if fit["converged"] else base_p
            lr_p = min(max(lr_p, 1e-6), 1 - 1e-6)
            tgt = y[i]
            up = 1.0 if tgt > 0 else 0.0
            for arm, p in (("BASE", base_p), ("LR8", lr_p)):
                conn.execute(
                    "INSERT INTO walkforward_pred VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    ("DIRECTION", run_id, arm, dates[i], dates[i], None, None,
                     p, (p - up) ** 2, tgt, 1))
    conn.commit()
    return {"run_id": run_id, "track": "DIRECTION",
            **summarize(conn, run_id, prereg, track="DIRECTION")}


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(ROOT / "data" / "research.db"))
    ap.add_argument("--prereg", default=str(
        ROOT / "docs" / "research" / "volatility-walkforward-prereg-2026-12-13.json"))
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--track", default="BOTH", choices=["SCALE", "DIRECTION", "BOTH"])
    ap.add_argument("--no-verdict", action="store_true")
    args = ap.parse_args(argv)
    from research.verdict import decide
    prereg_path = Path(args.prereg)
    if not prereg_path.is_file():
        raise SystemExit(f"frozen prereg missing: {prereg_path} (run tools/write_prereg.py first)")
    prereg = json.loads(prereg_path.read_text(encoding="utf-8"))
    if "prereg_sha256" not in prereg or "windows" not in prereg:
        raise SystemExit(f"prereg not frozen (missing sha256/windows): {prereg_path}")
    conn = open_research(args.db, create=False)
    out = {}
    if args.track in ("SCALE", "BOTH"):
        rid = args.run_id if args.track == "SCALE" else f"{args.run_id}_scale"
        res = run(conn, prereg, rid)
        print(f"[SCALE] {rid} means={res['means']}")
        out["SCALE"] = decide(conn, rid, prereg, "SCALE") if not args.no_verdict else None
        out["SCALE_run"] = rid
    if args.track in ("DIRECTION", "BOTH"):
        rid = args.run_id if args.track == "DIRECTION" else f"{args.run_id}_dir"
        res = run_direction(conn, prereg, rid)
        print(f"[DIRECTION] {rid} means={res['means']}")
        out["DIRECTION"] = decide(conn, rid, prereg, "DIRECTION") if not args.no_verdict else None
        out["DIRECTION_run"] = rid
    for k in ("SCALE", "DIRECTION"):
        if out.get(k):
            r = out[k]
            print(f"VERDICT {k}: {r['verdict']} top={r['top_arm']} "
                  f"diff={r['primary_diff']:.6f} ci=[{r['ci_lo']:.6f},{r['ci_hi']:.6f}] "
                  f"run={out[k+'_run']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
