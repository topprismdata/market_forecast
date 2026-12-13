#!/usr/bin/env python3
"""v0 区间覆盖率回测（BACKTEST，非前瞻证据）。

口径：docs/research/coverage-backtest-prereg-2026-12-13.json（跑之前冻结）。
预测路径与生产完全同一函数 `run_daily.predict`；不用库里的 forecast，因为库还没有历史预测。

用法：
  python3 tools/coverage_backtest.py [db] [asset] [--json out.json]
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from ledger.ledger import LedgerError, connect, record_outcome  # noqa: E402
import run_daily  # noqa: E402

PREREG = json.loads(
    (Path(__file__).resolve().parents[1]
     / "docs/research/coverage-backtest-prereg-2026-12-13.json").read_text())
LEVELS = tuple(PREREG["horizons"]["h=1"]["levels"])
HORIZON_IDS = ("H_CLOSE_1", "H_CLOSE_5", "H_CLOSE_10", "H_CLOSE_21")
HORIZONS = (1, 5, 10, 21)
MIN_SIGMA_OBS = PREREG["population"]["min_sigma_obs"]
# 官方 NYSE 假日表的首年（docs/research/nyse/README.md：仅 2026–2028）。表外年份只能进 PROVISIONAL。
# OFFICIAL 档的边界不再硬编码年份：以库里 session_calendar 的覆盖为准（有官方日历即权威）。
# 无 session_calendar 时退回假日表可推导年份（DERIVED），表外只能算 PROVISIONAL。
OFFICIAL_FROM_FALLBACK = "2026-01-01"


def binom_two_sided(k: int, n: int, p: float) -> float:
    """精确二项双侧 p 值（不引 scipy）。"""
    def logpmf(i):
        return (math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                + i * math.log(p) + (n - i) * math.log(1 - p))
    obs = math.exp(logpmf(k))
    tot = sum(math.exp(logpmf(i)) for i in range(n + 1) if math.exp(logpmf(i)) <= obs * (1 + 1e-9))
    return min(1.0, tot)


def settle(db: str, asset: str, hid: str, target: str):
    """生产结算：抄一份库，调 record_outcome，读回 (realized, base, end)。

    结算失败（VOID_NOT_SETTLED / 日历 NONE / 缺口）一律返回 None —— 不计入，不估算。
    """
    import shutil, sqlite3, tempfile
    tmp = Path(tempfile.mkdtemp()) / "s.db"
    if db in ("", ":memory:"):
        return None, None, None
    shutil.copy(db, tmp)
    c2 = sqlite3.connect(tmp)

    c2.row_factory = sqlite3.Row
    try:
        tkey = record_outcome(c2, asset, hid, target, "2099-01-01T00:00:00+00:00")
        row = c2.execute(
            "SELECT realized_return FROM outcome_ledger WHERE target_key=?", (tkey,)).fetchone()
        base = c2.execute(
            "SELECT MAX(session_date) FROM daily_observation WHERE asset_id=? AND session_date < ?",
            (asset, target)).fetchone()[0]
        endd = c2.execute(
            "SELECT session_date FROM daily_observation WHERE asset_id=? AND session_date > ?"
            " ORDER BY session_date LIMIT 1 OFFSET ?", (asset, base, 0)).fetchone()
        return row[0], base, endd[0] if endd else None
    except (LedgerError, Exception):
        return None, None, None
    finally:
        c2.close()
        shutil.rmtree(tmp.parent, ignore_errors=True)


def _official_from(conn, asset: str) -> str:
    """OFFICIAL 档起点：session_calendar 覆盖的首日；无官方日历则为假日表可推导首年。"""
    row = conn.execute(
        "SELECT MIN(session_date) FROM session_calendar WHERE asset_id=?", (asset,)).fetchone()
    return row[0] if row and row[0] else OFFICIAL_FROM_FALLBACK


def structure_ok(conn, asset: str, target: str, h: int) -> bool:
    """历史窗口（官方假日表外）的替身校验：无法证明结算终点是第 h 个交易日时，
    退而要求 base 与 target 之间存在恰好 h-1 根已落库 bar —— 即库序列与日历同构（无缺口）。
    这不是缺口检测（缺掉的交易日结构上不可见），只是"没有内部空洞"的必要条件，
    所以该档标 PROVISIONAL，不参与正负判决。
    """
    n = conn.execute(
        "SELECT COUNT(*) FROM daily_observation WHERE asset_id=? AND session_date<? AND session_date>?",
        (asset, target, _nth_before(conn, asset, target, h)),
    ).fetchone()[0]
    return n == h - 1


def _nth_before(conn, asset: str, target: str, h: int) -> str | None:
    r = conn.execute(
        "SELECT session_date FROM daily_observation WHERE asset_id=? AND session_date<?"
        " ORDER BY session_date DESC LIMIT 1 OFFSET ?", (asset, target, h - 1),
    ).fetchone()
    return r[0] if r else None


def run(conn, asset: str, db_path: str = "") -> dict:
    rows = conn.execute(
        "SELECT session_date, c FROM daily_observation WHERE asset_id=? ORDER BY session_date",
        (asset,),
    ).fetchall()
    sessions = [r[0] for r in rows]
    closes = [r[1] for r in rows]
    pos = {d: i for i, d in enumerate(sessions)}

    official_from = _official_from(conn, asset)
    pre2026 = sum(1 for d in sessions if d < official_from)
    out = {"asset": asset, "bars": len(rows), "bars_pre2026_no_official_calendar": pre2026,
           "window": [sessions[0], sessions[-1]] if rows else None,
           "label": "BACKTEST", "prereg": PREREG["version"],
           "note": "判决只认 OFFICIAL 档；历史年份在 history_provisional，仅诊断。",
           "sample_tiers": PREREG["population"].get("sample_tiers"),
           "horizons": {}}

    # 两个档位，判决只认 OFFICIAL 档：
    #   OFFICIAL     —— T 与结算窗口全落在 NYSE 假日表（2026–2028）内：走生产 record_outcome，权威。
    #   PROVISIONAL  —— 表外年份（库里有 2024-12 起的 bar，但官方快照只覆盖 2026–2028）：
    #                   settlement 无法做日历级缺口检测，改走 structure_ok；样本更多，但只作诊断。

    for hid, h in zip(HORIZON_IDS, HORIZONS):
        recs = []
        hist = []
        unsettled = []
        # 预测在 T：输入严格 < T（与生产 predict 同口径）。
        # 结算量直接问生产 record_outcome，不在这里重建公式（v1 的错位正是自建公式造成）。
        for i in range(MIN_SIGMA_OBS + 1, len(rows) - h + 1):
            t = sessions[i]
            # ADR 0001 方案 D：target_date = C_{T+h-1} = sessions[i+h-1]（h=1 即当日收盘）
            target = sessions[i + h - 1]
            try:
                m = run_daily.predict(conn, asset, t)
            except SystemExit:
                continue
            # 观测窗（σ̂ 取过去 MIN_SIGMA_OBS 根）与结算窗口都须在官方表内
            official = sessions[i - MIN_SIGMA_OBS] >= official_from
            if official:
                realized, base, endd = settle(db_path, asset, hid, target)
                if realized is None:
                    unsettled.append(t)
                    continue
            else:
                base = _nth_before(conn, asset, target, h)
                if base is None or not structure_ok(conn, asset, target, h):
                    unsettled.append(t)
                    continue
                realized = float(conn.execute(
                    "SELECT c FROM daily_observation WHERE asset_id=? AND session_date=?", (asset, target)).fetchone()[0]) / \
                    float(conn.execute(
                    "SELECT c FROM daily_observation WHERE asset_id=? AND session_date=?", (asset, base)).fetchone()[0]) - 1.0
                endd = target
            sigma = m["sigma"]
            q = m["quantiles"]
            (recs if official else hist).append({
                "t": t, "target": target, "base": base, "end": endd,
                "realized": realized, "sigma": sigma, "mu": m["mu"],
                "inside_central": q[0] <= realized <= q[-1],
                "z": (realized - m["mu"]) / sigma,
                "per_level": {str(tau): (realized <= zt) for tau, zt in
                              zip(LEVELS, q)},
            })
        stride = [r for j, r in enumerate(recs) if j % h == 0]  # 非重叠抽样
        stats = {"all": _summ(recs, h), "nonoverlap": _summ(stride, h),
                 "history_provisional": _summ(hist, h)}
        stats["n_unsettled"] = len(unsettled)
        stats["unsettled_sample"] = unsettled[:3]
        out["horizons"][f"h={h}"] = stats
    return out


def _summ(sample: list[dict], h: int) -> dict:
    n = len(sample)
    if n == 0:
        return {"n": 0, "coverage": None}
    k = sum(r["inside_central"] for r in sample)
    zs = [r["z"] for r in sample]
    return {
        "n": n, "hits": k, "coverage": round(k / n, 4),
        "binom_p_vs_0.80": round(binom_two_sided(k, n, 0.80), 4),
        "z_mean": round(statistics.fmean(zs), 4),
        "z_std": round(statistics.stdev(zs), 4) if n > 1 else None,
        "per_level_cov": {tau: round(sum(r["per_level"][tau] for r in sample) / n, 4)
                          for tau in map(str, LEVELS)},
        "mean_sigma": round(statistics.fmean(r["sigma"] for r in sample), 6),
        "mean_abs_realized": round(statistics.fmean(abs(r["realized"]) for r in sample), 6),
    }


def verdict(res: dict) -> tuple[str, str]:
    a = PREREG["acceptance"]
    h1 = res["horizons"]["h=1"]["all"]
    if h1["n"] < 200:
        return "INSUFFICIENT", f"h=1 可用样本 {h1['n']} < 200"
    lo, hi = a["pass_band"]
    cov = h1["coverage"]
    zstd = h1["z_std"]
    within_scale = zstd is not None and 0.85 <= zstd <= 1.18
    if cov < lo:
        return "UNDERCOVER", f"h=1 中央区间实际覆盖 {cov:.3f} < {lo}"
    if cov > hi:
        return "OVERCOVER", f"h=1 中央区间实际覆盖 {cov:.3f} > {hi}"
    if not within_scale:
        return "SCALE_MISMATCH", f"覆盖率 {cov:.3f} 在带内，但 z 标准差 {zstd} 不在 [0.85,1.18]"
    return "PASS", f"h=1 覆盖 {cov:.3f} ∈ [{lo},{hi}]，z 标准差 {zstd} ∈ [0.85,1.18]"


def main(argv: list[str]) -> int:
    pos = [a for a in argv[1:] if not a.startswith("--")]
    db = pos[0] if pos and pos[0].endswith(".db") else "data/ledger.db"
    asset = pos[1] if len(pos) > 1 else "SPY"
    res = run(connect(db), asset, db)
    v, why = verdict(res)
    res["verdict"] = {"code": v, "reason": why}

    print(f"[{res['label']}] {asset} bars={res['bars']} window={res['window']} prereg={res['prereg']}"
          f" bars_pre2026_no_official_calendar={res['bars_pre2026_no_official_calendar']}")
    for h, st in res["horizons"].items():
        a, n = st["all"], st["nonoverlap"]
        if not a["n"]:
            print(f"{h:6s} n=0")
            continue
        print(f"{h:6s} all: n={a['n']:4d} cover={a['coverage']:.3f} p={a['binom_p_vs_0.80']:.3f} "
              f"z_std={a['z_std']} | nonoverlap: n={n['n']:3d} cover={n['coverage']} "
              f"z_std={n['z_std']} | mean σ={a['mean_sigma']:.5f} mean|r|={a['mean_abs_realized']:.5f}")
    for h, st in res["horizons"].items():
        hp = st["history_provisional"]
        if hp["n"]:
            print(f"{h:6s} PROVISIONAL(表外年份,无官方日历): n={hp['n']:4d} cover={hp['coverage']:.3f} "
                  f"z_std={hp['z_std']}")
    for h, st in res["horizons"].items():
        if st.get("n_unsettled"):
            print(f"{h}: unsettled={st['n_unsettled']} sample={st['unsettled_sample']}")
    print(f"VERDICT: {v} — {why}")
    out = next((a.split("=", 1)[1] for a in argv if a.startswith("--json=")), None)
    if out:
        Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False))
        print(f"wrote {out}")
    return {"PASS": 0, "INSUFFICIENT": 2}.get(v, 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
