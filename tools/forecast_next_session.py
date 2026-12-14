#!/usr/bin/env python3
"""下一交易日波动区间估算（研究轨，只读；供人工使用，不写库、不出仓位）。

用法：
  python3 tools/forecast_next_session.py                 # 用库内最新 bar
  python3 tools/forecast_next_session.py --close 705.29 --date 2026-12-11
  python3 tools/forecast_next_session.py --close 706.1  # 日期缺省=最近一个交易日

输入：最新收盘价（库内最后一根 bar 或 --close 覆盖）；收益序列取自
`data/research.db` 的 bars_raw（SPY），末条收益由给定收盘价与前一日收盘算出。
日历：用 research.nyse_hist 的官方会话表求「给定日期之后的下一个交易日」
（年份无官方表 → SystemExit，不派生工作日充数）。

模型（与预注册 2026-12-13 同口径，超参数硬编码为冻结值）：
- M0 样本标准差 60 日；M1 EWMA λ=0.94/warmup 250
- M2/M3 GARCH(1,1)/GJR：在末 1000 个收益上重拟合（= 预注册 train 窗长），σ 取
  该训练段末端的一步预测（函数与运行器同一个 garch_next_sigma_pct）。运行器是
  每窗冻结参数、递归跑全历史；本工具是发估时点重拟合、递归跑训练段——两者数值
  一致（β^1000 ≈ 3e-51，路径窗差异实测 0.00 pp），但口径不同，勿混称。
  不收敛 → 回退 M0
输出：逐臂 σ 与 1σ/2σ 区间；决策条款口径取自最后一轮判决（top=M3）。
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from research import scales  # noqa: E402
from research.nyse_hist import sessions_for_year  # noqa: E402

TRAIN = 1000          # 预注册 train 窗（GARCH 拟合段）
M0_WINDOW = 60
M1_LAMBDA, M1_WARMUP = 0.94, 250


def load_closes(db: Path) -> tuple[list[str], list[float]]:
    conn = sqlite3.connect(db)
    rows = conn.execute(
        "SELECT session_date, c FROM bars_raw WHERE asset_id='SPY' ORDER BY session_date"
    ).fetchall()
    conn.close()
    if len(rows) < 2:
        raise SystemExit(f"need >=2 bars in {db}, got {len(rows)}")
    return [r[0] for r in rows], [float(r[1]) for r in rows]


def next_session(day: str) -> str:
    """day 之后的下一个官方交易日；年份无官方表 → SystemExit（不派生工作日）。"""
    year = int(day[:4])
    sessions = sessions_for_year(year)
    if sessions is None:
        raise SystemExit(f"{year}: no official calendar in research.nyse_hist; "
                         f"refusing to derive weekdays")
    for d in sessions:
        if d > day:
            return d
    nxt = sessions_for_year(year + 1)
    if nxt is None:
        raise SystemExit(f"{year + 1}: no official calendar; cannot find next session")
    return nxt[0]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(ROOT / "data" / "research.db"))
    ap.add_argument("--close", type=float, default=None,
                    help="最新收盘价（缺省取库内最后一根 bar）")
    ap.add_argument("--date", default=None,
                    help="该收盘价的日期（缺省=库内最后一根 bar 的日期）")
    args = ap.parse_args(argv)

    dates, closes = load_closes(Path(args.db))
    if args.close is not None:
        if args.date is None or args.date == dates[-1]:
            closes[-1] = args.close          # 覆盖库内最后一根收盘（无新 bar）
        else:
            if args.date < dates[-1]:
                raise SystemExit(f"--date {args.date} is before lib last bar {dates[-1]}")
            sessions = sessions_for_year(int(args.date[:4]))
            if sessions is None or args.date not in sessions:
                raise SystemExit(f"--date {args.date} is not an official session "
                                 f"(research.nyse_hist has no such trading day)")
            # 必须是末 bar 的**紧邻**下一交易日：否则这里追加的是一根跨多会话的
            # 假 bar，末收益会变成跨两日的收益（实测 --date 跳会话会造出 44% 的 σ）。
            nxt = next_session(dates[-1])
            if args.date != nxt:
                raise SystemExit(f"--date {args.date} is not the session immediately "
                                 f"after lib last bar {dates[-1]} (expected {nxt}); "
                                 f"appending it would fabricate a multi-session return")
            closes.append(args.close)        # 新交易日：追加，收益由前收算出
            dates.append(args.date)
    elif args.date is not None and args.date != dates[-1]:
        raise SystemExit(f"--date given without --close, but lib last bar is {dates[-1]}")

    close = closes[-1]
    day = dates[-1]
    nxt = next_session(day)
    import numpy as np
    y = np.zeros(len(closes))
    y[1:] = np.array(closes[1:]) / np.array(closes[:-1]) - 1.0

    sig = {"M0": scales.sigma_m0(y, y.size, window=M0_WINDOW),
           "M1": scales.sigma_m1(y, y.size, lam=M1_LAMBDA, warmup=M1_WARMUP)}
    fits = {}
    for arm, gjr in (("M2", False), ("M3", True)):
        s, fit = scales.sigma_m2_or_m3(y[-TRAIN:], None, gjr)
        fits[arm] = fit
        sig[arm] = s
    print(f"input : close={close:.2f} on {day}  (series n={len(closes)})")
    print(f"next  : {nxt} (official calendar)")
    print(f"sigma : daily | annualized | 1s band | 2s band   (close {close:.2f})")
    for arm in ("M0", "M1", "M2", "M3"):
        s = sig[arm]
        note = "" if arm not in fits or fits[arm].converged else "  [fallback: not converged]"
        print(f"  {arm}: {s*100:6.3f}% | {s*100*(252**0.5):6.2f}% | "
              f"[{close*(1-s):8.2f}, {close*(1+s):8.2f}] | "
              f"[{close*(1-2*s):8.2f}, {close*(1+2*s):8.2f}]{note}")
    print(f"fits  : " + ", ".join(f"{a} converged={fits[a].converged} "
                                 f"n_iter={fits[a].n_iter}" for a in ("M2", "M3")))
    print("note  : 波动估计，非方向预测；不构成仓位建议（信念层不产出收益/仓位）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
