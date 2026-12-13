#!/usr/bin/env python3
"""独立复算门：只读 research.db，从 walkforward_pred 重算判决并与 verdict 行比对。

任何不一致 → exit 1（不写库）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from research.db import open_research  # noqa: E402
from research.verdict import block_bootstrap_ci  # noqa: E402


def recompute(conn, run_id: str, track: str, prereg_path: Path) -> dict:
    prereg = json.loads(prereg_path.read_text(encoding="utf-8"))
    arms = prereg["arms_scale"] if track == "SCALE" else prereg["arms_direction"]
    base = "M0" if track == "SCALE" else "BASE"
    col = "qlike" if track == "SCALE" else "brier"
    means = {}
    for a in arms:
        v = conn.execute(f"SELECT AVG({col}) FROM walkforward_pred WHERE track=?"
                         " AND run_id=? AND arm=?", (track, run_id, a)).fetchone()[0]
        if v is not None:
            means[a] = v
    ranked = sorted(means, key=lambda a: (means[a], a))
    top = ranked[0] if ranked[0] != base else ranked[1]
    rows = conn.execute(
        f"SELECT p.target_date, p.{col}-q.{col} FROM walkforward_pred p JOIN walkforward_pred q "
        "ON p.track=q.track AND p.run_id=q.run_id AND p.target_date=q.target_date AND q.arm=? "
        "WHERE p.track=? AND p.run_id=? AND p.arm=? ORDER BY p.target_date",
        (base, track, run_id, top)).fetchall()
    import numpy as np
    d = np.array([r[1] for r in rows], dtype=float)
    lo, hi = block_bootstrap_ci(d, prereg["bootstrap"]["block_mean"],
                               prereg["bootstrap"]["n"], prereg["bootstrap"]["seed"])
    per_window = {}
    for w in prereg["windows"]:
        sub = [r[1] for r in rows if w["test_start"] <= r[0] <= w["test_end"]]
        if sub:
            per_window[w["window_id"]] = float(np.mean(sub))
    win_rate = float(np.mean([v < 0 for v in per_window.values()])) if per_window else 0.0
    missing = [y for y, s in prereg["calendar_years"].items() if s != "OFFICIAL"]
    tested = conn.execute("SELECT COUNT(*) FROM walkforward_pred WHERE track=? AND run_id=?",
                          (track, run_id)).fetchone()[0]
    missing_frac = 0.0
    if missing and tested:
        q = "SELECT COUNT(*) FROM walkforward_pred WHERE track=? AND run_id=? AND (" + \
            " OR ".join("target_date LIKE ?" for _ in missing) + ")"
        missing_frac = conn.execute(q, (track, run_id, *[f"{y}-%" for y in missing])).fetchone()[0] / tested
    calib = None
    if track == "DIRECTION":
        rows2 = conn.execute(
            "SELECT p_up, realized_return FROM walkforward_pred WHERE track='DIRECTION'"
            " AND run_id=? AND arm=? ORDER BY target_date", (run_id, top)).fetchall()
        ps = np.array([r[0] for r in rows2], dtype=float)
        ys = (np.array([r[1] for r in rows2], dtype=float) > 0).astype(float)
        if len(ps) > 10 and 0 < ps.mean() < 1:
            eps = 1e-6
            lg = np.log(np.clip(ps, eps, 1-eps)/(1-np.clip(ps, eps, 1-eps)))
            A = np.vstack([np.ones_like(lg), lg]).T
            try:
                calib = float(np.linalg.lstsq(A, ys, rcond=None)[0][1])
            except np.linalg.LinAlgError:
                calib = None
    if missing_frac > prereg["failure_rule"]["insufficient_evidence_missing_year_frac"]:
        verdict = "INSUFFICIENT_EVIDENCE"
    elif (float(np.mean(d)) < 0 and hi < 0
          and win_rate >= prereg["gate"]["window_win_rate"]
          and (track != "DIRECTION" or (calib is not None and
               prereg["gate"]["direction_calibration_slope"][0] <= calib <=
               prereg["gate"]["direction_calibration_slope"][1]))):
        verdict = "GAIN"
    else:
        verdict = "NO_GAIN"
    return {"verdict": verdict, "top_arm": top, "primary_diff": float(np.mean(d)),
            "ci_lo": lo, "ci_hi": hi,
            "per_window": per_window, "win_rate": win_rate,
            "calibration_slope": calib}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(ROOT / "data" / "research.db"))
    ap.add_argument("--prereg", default=str(
        ROOT / "docs" / "research" / "volatility-walkforward-prereg-2026-12-13.json"))
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--track", default=None, help="SCALE / DIRECTION；缺省两者都比")
    args = ap.parse_args(argv)
    conn = open_research(args.db, create=False)
    tracks = [args.track] if args.track else ["SCALE", "DIRECTION"]
    ok = True
    for track in tracks:
        row = conn.execute(
            "SELECT verdict, top_arm, primary_diff, ci_lo, ci_hi, eras_json FROM verdict"
            " WHERE track=? AND run_id=?", (track, args.run_id)).fetchone()
        if row is None:
            print(f"MISSING verdict row: track={track} run_id={args.run_id}")
            ok = False
            continue
        got = recompute(conn, args.run_id, track, Path(args.prereg))
        decl = {"verdict": row[0], "top_arm": row[1], "primary_diff": row[2],
                "ci_lo": row[3], "ci_hi": row[4]}
        errs = [k for k in ("verdict", "top_arm") if decl[k] != got[k]]
        for k in ("primary_diff", "ci_lo", "ci_hi"):
            if abs(decl[k] - got[k]) > 1e-9:
                errs.append(k)
        eras = json.loads(row[5])
        if abs(eras["win_rate"] - got["win_rate"]) > 1e-9:
            errs.append("win_rate")
        if track == "DIRECTION":
            dc = eras.get("calibration_slope")
            if (dc is None) != (got["calibration_slope"] is None) or (
                    dc is not None and abs(dc - got["calibration_slope"]) > 1e-9):
                errs.append("calibration_slope")
        if errs:
            ok = False
            print(f"MISMATCH track={track}: {errs}\n  declared={decl}\n  recomputed={got}")
        else:
            print(f"OK track={track}: verdict={got['verdict']} top={got['top_arm']}"
                  f" diff={got['primary_diff']:.6f} ci=[{got['ci_lo']:.6f},{got['ci_hi']:.6f}]")
    print("OK: verdict reproduced" if ok else "FAIL: verdict mismatch")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
