#!/usr/bin/env python3
"""生成预注册文件（spec §4.4）：窗口表、臂、bootstrap、门禁、价格基准、日历状态。

预注册一旦落盘并计过 sha256，运行后不得改动；任何修改必须走 revision_log。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from research.db import open_research  # noqa: E402
from research.nyse_hist import HOLIDAY_TABLE, sessions_for_year  # noqa: E402

WARMUP = 253
TRAIN = 1000
TEST = 250
STRIDE = 250
N_WINDOWS = 10


def _sessions(conn) -> list[str]:
    """日历会话（不是库内 bar）：避免缺 bar 导致窗口错位。

    只取有官方日历年表（HOLIDAY_TABLE）+ 库内确有 bar 的年份区间。
    """
    rows = conn.execute("SELECT MIN(session_date), MAX(session_date) FROM bars_raw").fetchone()
    if rows[0] is None:
        return []
    y0, y1 = int(rows[0][:4]), int(rows[1][:4])
    out: list[str] = []
    for y in range(y0, y1 + 1):
        s = sessions_for_year(y)
        if s is None:
            continue
        out.extend(s)
    lo, hi = rows[0], rows[1]
    return [d for d in out if lo <= d <= hi]


def build_prereg(conn, freeze_date: str) -> dict:
    sess = _sessions(conn)
    need = WARMUP + TRAIN + TEST + STRIDE * (N_WINDOWS - 1)
    if len(sess) < need:
        raise SystemExit(
            f"insufficient history: have {len(sess)} sessions, need {need} "
            f"(warmup {WARMUP} + train {TRAIN} + test {TEST} + {STRIDE}x{N_WINDOWS-1})"
        )
    windows = []
    for k in range(N_WINDOWS):
        t0 = WARMUP - 1 + k * STRIDE                      # 训练窗首日下标
        train_start, train_end = sess[t0], sess[t0 + TRAIN - 1]
        test_start = t0 + TRAIN
        test_end = sess[test_start + TEST - 1]
        windows.append({
            "window_id": f"w{k:02d}",
            "train_start": train_start, "train_end": train_end,
            "test_start": sess[test_start], "test_end": test_end,
        })
        assert train_end == sess[test_start - 1], (train_end, sess[test_start - 1])
    years = {r[0]: r[1] for r in conn.execute(
        "SELECT year, status FROM calendar_year_status")}
    cal_years = {str(y): years.get(y, "MISSING_OFFICIAL") for y in range(2011, 2027)}
    return {
        "prereg_version": 1,
        "freeze_date": freeze_date,
        "asset": "SPY",
        "price_basis": "RAW_CLOSE_DIVIDENDS_INCLUDED",
        "source": "Yahoo Finance chart API range=15y interval=1d, indicators.quote.close",
        "warmup": WARMUP, "train": TRAIN, "test": TEST, "stride": STRIDE,
        "n_windows": N_WINDOWS,
        "windows": windows,
        "arms_scale": ["M0", "M1", "M2", "M3"],
        "arms_direction": ["BASE", "LR8"],
        "scale_model": {"M0_window": 60, "M1_lambda": 0.94, "M1_warmup": 250,
                        "garch_pct_returns": True, "garch_fallback": "M0"},
        "direction_model": {"n_features": 8, "l2_lambda": 1.0, "intercept_penalty": 0.0,
                            "base_window": 250, "base_min_obs": 20},
        "bootstrap": {"block_mean": 20, "n": 10000, "seed": 20261213},
        "gate": {"mean_lt_zero": True, "ci95_upper_lt_zero": True,
                 "window_win_rate": 0.60,
                 "direction_calibration_slope": [0.5, 1.5]},
        "failure_rule": {"insufficient_evidence_missing_year_frac": 0.20},
        "calendar_years": cal_years,
        "revision_log": [{"date": freeze_date, "note": "initial freeze"}],
    }


def canonical_sha256(prereg: dict) -> str:
    return hashlib.sha256(
        json.dumps(prereg, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(ROOT / "data" / "research.db"))
    ap.add_argument("--out", default=str(
        ROOT / "docs" / "research" / "volatility-walkforward-prereg-2026-12-13.json"))
    ap.add_argument("--freeze-date", default="2026-12-13")
    ap.add_argument("--force", action="store_true",
                    help="覆盖已存在的 prereg 文件（必须同时提供 --revision-note）")
    ap.add_argument("--revision-note", default=None,
                    help="--force 时的修订说明，追加进 revision_log")
    args = ap.parse_args(argv)
    out_path = Path(args.out)
    if out_path.exists() and not args.force:
        raise SystemExit(
            f"prereg already exists: {out_path}（拒绝覆盖；确需修订请加 "
            f"--force --revision-note）")
    if args.force and not args.revision_note:
        raise SystemExit("--force 需要 --revision-note（修订必须留痕）")
    conn = open_research(args.db, create=False)
    p = build_prereg(conn, args.freeze_date)
    if args.force:
        old_log: list = []
        if out_path.exists():
            old_log = list(json.loads(out_path.read_text(encoding="utf-8"))
                           .get("revision_log", []))
        p["revision_log"] = old_log + [
            {"date": args.freeze_date, "note": args.revision_note}]
    p["prereg_sha256"] = canonical_sha256({k: v for k, v in p.items()})
    out_path.write_text(json.dumps(p, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(f"prereg sha256={p['prereg_sha256']} windows={len(p['windows'])} "
          f"{p['windows'][0]['test_start']}..{p['windows'][-1]['test_end']} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
