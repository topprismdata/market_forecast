#!/usr/bin/env python3
"""独立复算门：只读 research.db，用 research.verdict.evaluate 复算判决并与 verdict 行比对。

复算入口与 decide() 同源（evaluate 为纯函数，不写库），保证「门复算的」与
「库里写的」出自同一代码路径。任何不一致 → exit 1（不写库）。
复算成功（所有请求 track 都有 verdict 行且复算无异常）时写逐 run 复算工件
（I3）到 docs/research/volatility-walkforward-run-<run_id>.json：
单 track 为平面结构（含 track 字段），双 track 为 {"run_id", "tracks": {...}}。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from research.db import open_research  # noqa: E402
from research.verdict import evaluate  # noqa: E402
from write_prereg import canonical_sha256  # noqa: E402


def verify_track(conn, run_id: str, track: str, prereg: dict) -> tuple[bool, dict | None]:
    """复算 + 比对。返回 (是否通过, 该 track 的工件记录)。

    verdict 行缺失或复算抛 RuntimeError → (False, None)。
    """
    row = conn.execute(
        "SELECT verdict, top_arm, primary_diff, ci_lo, ci_hi, eras_json, prereg_sha256"
        " FROM verdict WHERE track=? AND run_id=?", (track, run_id)).fetchone()
    if row is None:
        print(f"MISSING verdict row: track={track} run_id={run_id}")
        return False, None
    try:
        got = evaluate(conn, run_id, prereg, track)
    except RuntimeError as e:
        print(f"FAIL track={track}: recompute error: {e}")
        return False, None
    decl = {"verdict": row[0], "top_arm": row[1], "primary_diff": row[2],
            "ci_lo": row[3], "ci_hi": row[4]}
    eras = json.loads(row[5])
    errs = [k for k in ("verdict", "top_arm") if decl[k] != got[k]]
    for k in ("primary_diff", "ci_lo", "ci_hi"):
        if abs(decl[k] - got[k]) > 1e-9:
            errs.append(k)
    wr = eras.get("win_rate")
    if wr is None or abs(wr - got["win_rate"]) > 1e-9:
        errs.append("win_rate")
    pw_decl, pw_got = eras.get("per_window") or {}, got["per_window"]
    if set(pw_decl) != set(pw_got) or any(abs(pw_decl[k] - pw_got[k]) > 1e-9
                                          for k in pw_got):
        errs.append("per_window")
    if track == "DIRECTION":
        dc = eras.get("calibration_slope")
        if (dc is None) != (got["calibration_slope"] is None) or (
                dc is not None and abs(dc - got["calibration_slope"]) > 1e-9):
            errs.append("calibration_slope")
    # prereg sha 自洽：去掉 prereg_sha256 键重算 vs verdict 行
    stripped = {k: v for k, v in prereg.items() if k != "prereg_sha256"}
    if canonical_sha256(stripped) != row[6]:
        errs.append("prereg_sha256")
    rec = {"track": track, "windows": prereg["windows"], "means": got["means"],
           "per_window": got["per_window"], "win_rate": got["win_rate"],
           "calibration_slope": got["calibration_slope"], "n": got["n"],
           "verdict": got["verdict"], "ci": {"lo": got["ci_lo"], "hi": got["ci_hi"]},
           "prereg_sha256": row[6]}
    if errs:
        print(f"MISMATCH track={track}: {errs}\n  declared={decl}\n"
              f"  recomputed verdict={got['verdict']} top={got['top_arm']}"
              f" diff={got['primary_diff']:.6f}"
              f" ci=[{got['ci_lo']:.6f},{got['ci_hi']:.6f}]")
        return False, rec
    print(f"OK track={track}: verdict={got['verdict']} top={got['top_arm']}"
          f" diff={got['primary_diff']:.6f} ci=[{got['ci_lo']:.6f},{got['ci_hi']:.6f}]")
    return True, rec


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(ROOT / "data" / "research.db"))
    ap.add_argument("--prereg", default=str(
        ROOT / "docs" / "research" / "volatility-walkforward-prereg-2026-12-13.json"))
    ap.add_argument("--artifact-dir", default=str(ROOT / "docs" / "research"),
                    help="I3 复算工件目录")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--track", default=None, help="SCALE / DIRECTION；缺省两者都比")
    args = ap.parse_args(argv)
    prereg = json.loads(Path(args.prereg).read_text(encoding="utf-8"))
    conn = open_research(args.db, create=False)
    tracks = [args.track] if args.track else ["SCALE", "DIRECTION"]
    recs: dict[str, dict] = {}
    ok = True
    for track in tracks:
        passed, rec = verify_track(conn, args.run_id, track, prereg)
        ok = ok and passed
        if rec is not None:
            recs[track] = rec
    if len(recs) == len(tracks):
        # 单 track：平面含 track 字段；双 track：{"run_id", "tracks": {...}}
        artifact = ({"run_id": args.run_id, **recs[tracks[0]]} if len(tracks) == 1
                    else {"run_id": args.run_id, "tracks": recs})
        out = Path(args.artifact_dir) / f"volatility-walkforward-run-{args.run_id}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8")
        print(f"artifact: {out}")
    print("OK: verdict reproduced" if ok else "FAIL: verdict mismatch")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())