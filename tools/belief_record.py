#!/usr/bin/env python3
"""信念层记录：冻结下一交易日的 σ/区间，收盘后按同一口径判分（只读，不写库）。

子命令：
  freeze  从库内最新 bar 算 σ/区间，写出机器可读记录（预测在收盘前冻结）
  score   读取记录 + 目标日收盘（库内或 --close），逐臂判分

判分口径（与 docs/specs/2026-12-13-spy-volatility-walkforward-design.md §4.1 同式）：
  Y = C_target / C_base − 1，z = Y / σ̂，QLIKE = log σ̂² + Y²/σ̂²
单日 n=1：只有「是否落入 1σ/2σ 带」可判，QLIKE 仅作记录、不构成任何判决。
"""
from __future__ import annotations

import argparse
import json
import math
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from forecast_next_session import load_closes, next_session  # noqa: E402
from research import scales  # noqa: E402

TRAIN = 1000
M0_WINDOW = 60
M1_LAMBDA, M1_WARMUP = 0.94, 250


def _sigma_arms(dates: list[str], closes: list[float]) -> dict:
    import numpy as np
    y = np.zeros(len(closes))
    y[1:] = np.array(closes[1:]) / np.array(closes[:-1]) - 1.0
    out = {
        "M0": {"sigma": float(scales.sigma_m0(y, y.size, window=M0_WINDOW))},
        "M1": {"sigma": float(scales.sigma_m1(y, y.size, lam=M1_LAMBDA,
                                              warmup=M1_WARMUP))},
    }
    for arm, gjr in (("M2", False), ("M3", True)):
        fit = scales.fit_garch(100.0 * y[-TRAIN:], gjr=gjr)
        if not fit.converged:
            out[arm] = {"sigma": float(scales.sigma_m0(y, y.size, window=M0_WINDOW)),
                        "converged": False, "fallback": "M0"}
            continue
        s = scales.garch_next_sigma_pct(100.0 * y, fit.params, gjr=gjr) / 100.0
        out[arm] = {"sigma": float(s), "converged": bool(fit.converged),
                    "n_iter": int(fit.n_iter),
                    "params": {k: round(v, 6) for k, v in fit.params.items()}}
    return out


def _bands(sigma: float, close: float) -> dict:
    return {"band1": [round(close * (1 - sigma), 2), round(close * (1 + sigma), 2)],
            "band2": [round(close * (1 - 2 * sigma), 2), round(close * (1 + 2 * sigma), 2)]}


def cmd_freeze(args) -> int:
    dates, closes = load_closes(Path(args.db))
    base_date, base_close = dates[-1], float(closes[-1])
    target = next_session(base_date)
    arms = _sigma_arms(dates, closes)
    rec = {
        "record_id": args.record_id,
        "status": "PRE_CLOSE_FROZEN",
        "asset": "SPY",
        "base_date": base_date,
        "base_close": base_close,
        "target_date": target,
        "frozen_from": "data/research.db bars_raw（只读）",
        "series_n": len(closes),
        "note": "信念层波动预测；不含方向，不构成仓位建议",
        "arms": {a: {**v, **_bands(v["sigma"], base_close)} for a, v in arms.items()},
        "top_arm": "M3",
    }
    Path(args.out).write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n",
                              encoding="utf-8")
    print(f"froze {args.record_id}: base {base_date} {base_close:.2f} -> target {target}")
    for a, v in rec["arms"].items():
        print(f"  {a}: sigma={v['sigma']*100:.4f}%  1s={v['band1']}  2s={v['band2']}")
    return 0


def cmd_score(args) -> int:
    rec = json.loads(Path(args.record).read_text(encoding="utf-8"))
    target = rec["target_date"]
    conn = sqlite3.connect(Path(args.db))
    row = conn.execute("SELECT c FROM bars_raw WHERE asset_id='SPY' AND session_date=?",
                       (target,)).fetchone()
    conn.close()
    if row is None and args.close is None:
        raise SystemExit(f"{target}: 目标日收盘不在库内；用 --close 提供，或等数据落库")
    target_close = float(args.close) if args.close is not None else float(row[0])
    base_close = float(rec["base_close"])
    y = target_close / base_close - 1.0
    print(f"record   : {rec['record_id']}  status={rec['status']}")
    print(f"base     : {rec['base_date']} {base_close:.2f}")
    print(f"target   : {target} {target_close:.2f}   ({'库内' if row else '--close'})")
    print(f"realized : Y={y*100:+.4f}%")
    print(f"{'arm':<4} {'sigma':>8} {'z':>7} {'in1s':>6} {'in2s':>6} {'qlike':>9}")
    for arm in ("M0", "M1", "M2", "M3"):
        s = rec["arms"][arm]["sigma"]
        z = y / s
        in1 = abs(z) <= 1.0
        in2 = abs(z) <= 2.0
        q = math.log(s * s) + y * y / (s * s)
        print(f"{arm:<4} {s*100:7.4f}% {z:+7.3f} {str(in1):>6} {str(in2):>6} {q:11.6f}")
    print("note     : n=1 —— 只有带内/带外可判；QLIKE 仅记录，不构成判决")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("freeze", help="冻结预测")
    f.add_argument("--db", default=str(ROOT / "data" / "research.db"))
    f.add_argument("--out", required=True)
    f.add_argument("--record-id", required=True)
    f.set_defaults(func=cmd_freeze)
    s = sub.add_parser("score", help="收盘后判分")
    s.add_argument("--db", default=str(ROOT / "data" / "research.db"))
    s.add_argument("--record", required=True)
    s.add_argument("--close", type=float, default=None)
    s.set_defaults(func=cmd_score)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())