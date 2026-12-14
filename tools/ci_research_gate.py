#!/usr/bin/env python3
"""CI 复算门（research 轨）：只用已提交输入，无网络，从零重建研究库并验证可复现性。

步骤：
1. 从 `data/SPY_15y_20261213.json` + `docs/research/nyse/` 快照重建 research.db
   （确定性：同一 payload/文档 → 同一 bars_raw/日历层，已实测逐行一致）
2. 用生产 run_id `r20261214c` 双轨重跑（正控门与冻结预注册门在运行器内）
3. 两条独立复算门（SCALE / DIRECTION）必须 OK（exit 0）
4. 新工件与已提交工件逐字段比对：字符串/整数/verdict 精确、float 相对容差 1e-6。
   跨平台浮点非位级可复现（Nelder–Mead 路径 / libm / BLAS 差异；CI 实测
   per_window 相对偏差 ~5e-8，同平台重建则逐字节一致），1e-6 容差下任何语义
   回归（门禁窗口改动→均值漂移 ≥1e-3、bootstrap 种子改动→CI 漂移 ≥1e-3、
   verdict 翻转→字符串精确不等）仍会被抓
5. 负控 A：删空 `session_calendar_sourced` → 运行器 M4 日历门必须 SystemExit
6. 负控 B：篡改 verdict 行（先撤触发器再改 primary_diff）→ 复算门必须 MISMATCH/exit 1

任一步失败 → exit 1。用法：python3 tools/ci_research_gate.py
"""
from __future__ import annotations

import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN_ID = "r20261214c"
PAYLOAD = ROOT / "data" / "SPY_15y_20261213.json"
ARTIFACT_NAMES = [f"volatility-walkforward-run-{RUN_ID}_{t}.json"
                  for t in ("scale", "dir")]
FLOAT_REL_TOL = 1e-6  # 跨平台浮点复现容差；实测 CI 偏差 ~5e-8（见 docstring 步骤 4）


def _run(args, ok_codes=(0,)):
    cmd = [str(a) for a in args]
    print("+", " ".join(cmd))
    r = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    if r.returncode not in ok_codes:
        print(r.stdout, end="")
        print(r.stderr, end="", file=sys.stderr)
        raise SystemExit(f"FAIL: {' '.join(cmd)} exited {r.returncode}")
    return r


def _compare(a, b, path="artifact"):
    """递归比对两个 JSON 值；float 用相对容差，其余精确。返回最大相对偏差。"""
    if isinstance(a, dict):
        if set(a) != set(b):
            raise SystemExit(f"FAIL: artifact key mismatch at {path}: "
                             f"{sorted(a)} vs {sorted(b)}")
        return max((_compare(a[k], b[k], f"{path}.{k}") for k in a), default=0.0)
    if isinstance(a, list):
        if len(a) != len(b):
            raise SystemExit(f"FAIL: artifact list length mismatch at {path}")
        return max((_compare(x, y, f"{path}[{i}]")
                    for i, (x, y) in enumerate(zip(a, b))), default=0.0)
    if isinstance(a, float) and isinstance(b, float):
        if a != b:
            dev = abs(a - b) / max(abs(a), abs(b), 1e-300)
            if dev > FLOAT_REL_TOL:
                raise SystemExit(f"FAIL: artifact float mismatch at {path}: "
                                 f"{a!r} vs {b!r} (rel {dev:.3e})")
            return dev
        return 0.0
    if a != b:
        raise SystemExit(f"FAIL: artifact value mismatch at {path}: {a!r} vs {b!r}")
    return 0.0


def main() -> int:
    py = sys.executable
    tmp = Path(tempfile.mkdtemp(prefix="ci-research-"))
    db = tmp / "research.db"
    art = tmp / "artifacts"
    print(f"== workdir: {tmp}")

    print("== 1/6 rebuild research db from committed inputs (no network)")
    _run([py, "tools/fetch_spy_history.py", "--from-file", PAYLOAD, "--db", db])
    _run([py, "tools/record_calendar_history.py", db])

    print("== 2/6 dual-track run with production run_id")
    _run([py, "tools/run_walkforward.py", "--db", db, "--run-id", RUN_ID,
          "--track", "BOTH"])

    print("== 3/6 independent recompute gates")
    _run([py, "tools/verify_vol_research.py", "--db", db, "--artifact-dir", art,
          "--run-id", f"{RUN_ID}_scale", "--track", "SCALE"])
    _run([py, "tools/verify_vol_research.py", "--db", db, "--artifact-dir", art,
          "--run-id", f"{RUN_ID}_dir", "--track", "DIRECTION"])

    print("== 4/6 artifact reproducibility vs committed")
    for name in ARTIFACT_NAMES:
        got = json.loads((art / name).read_text(encoding="utf-8"))
        want = json.loads((ROOT / "docs" / "research" / name).read_text(encoding="utf-8"))
        dev = _compare(got, want, name)
        print(f"   OK {name} (max rel float dev {dev:.1e})")

    print("== 5/6 negative control A: M4 calendar gate must fire without sourced rows")
    db_a = tmp / "negA.db"
    shutil.copy(db, db_a)
    c = sqlite3.connect(db_a)
    c.execute("DELETE FROM session_calendar_sourced")
    c.commit()
    c.close()
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "tools"))
    from research.db import open_research
    from run_walkforward import _check_sourced
    conn = open_research(db_a, create=False)
    try:
        _check_sourced(conn)
    except SystemExit as e:
        print(f"   OK gate fired: {str(e).splitlines()[0]}")
    else:
        raise SystemExit("FAIL: calendar gate did not fire (vacuous gate)")
    finally:
        conn.close()

    print("== 6/6 negative control B: tampered verdict must be rejected")
    db_b = tmp / "negB.db"
    shutil.copy(db, db_b)
    c = sqlite3.connect(db_b)
    c.execute("DROP TRIGGER verdict_single_write")
    c.execute("DROP TRIGGER verdict_no_delete")
    c.execute("UPDATE verdict SET primary_diff=0.99 WHERE track='SCALE'")
    c.commit()
    c.close()
    r = _run([py, "tools/verify_vol_research.py", "--db", db_b,
              "--artifact-dir", tmp / "artB",
              "--run-id", f"{RUN_ID}_scale", "--track", "SCALE"], ok_codes=(0, 1))
    if r.returncode != 1 or "MISMATCH" not in (r.stdout + r.stderr):
        print(r.stdout, end="")
        print(r.stderr, end="", file=sys.stderr)
        raise SystemExit("FAIL: verifier accepted tampered verdict (vacuous recompute)")
    print("   OK verifier rejected tampered verdict (MISMATCH, exit 1)")

    print("CI RESEARCH GATE: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
