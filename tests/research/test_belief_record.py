"""tools/belief_record.py：冻结/判分的边界测试。

钉住三件事：
1. freeze 的目标日取自官方日历（周五 → 周一），σ/区间与 walk-forward 臂同口径。
2. score 的带内/带外判定用 |z| ≤ 1 / ≤ 2。
3. 目标日收盘缺失且未给 --close → SystemExit（不静默判 0）。
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests" / "research"))

import numpy as np

from conftest import _seeded_db  # noqa: E402
from research.nyse_hist import sessions_for_year  # noqa: E402
from forecast_next_session import load_closes, next_session  # noqa: E402
from research import scales  # noqa: E402
import belief_record as br  # noqa: E402


def _freeze(tmp_path):
    out = tmp_path / "rec.json"
    assert br.main(["freeze", "--db", str(tmp_path / "research.db"),
                    "--out", str(out), "--record-id", "t1"]) == 0
    return json.loads(out.read_text(encoding="utf-8"))


def _score(tmp_path, close):
    assert br.main(["score", "--db", str(tmp_path / "research.db"),
                    "--record", str(tmp_path / "rec.json"),
                    "--close", repr(close)]) == 0


def test_freeze_target_is_next_official_session(tmp_path):
    _seeded_db(tmp_path).close()
    dates, closes = load_closes(tmp_path / "research.db")
    rec = _freeze(tmp_path)
    assert rec["target_date"] == next_session(dates[-1])
    assert rec["target_date"] in sessions_for_year(int(rec["target_date"][:4]))
    assert rec["base_date"] == dates[-1]
    assert rec["base_close"] == pytest.approx(closes[-1])


def test_freeze_sigma_matches_walkforward_arms(tmp_path):
    _seeded_db(tmp_path).close()
    _, closes = load_closes(tmp_path / "research.db")
    rec = _freeze(tmp_path)
    y = np.zeros(len(closes))
    y[1:] = np.array(closes[1:]) / np.array(closes[:-1]) - 1.0
    assert rec["arms"]["M0"]["sigma"] == pytest.approx(
        scales.sigma_m0(y, y.size, window=60))
    assert rec["arms"]["M1"]["sigma"] == pytest.approx(
        scales.sigma_m1(y, y.size, lam=0.94, warmup=250))
    fit = scales.fit_garch(100.0 * y[-1000:], gjr=True)
    assert rec["arms"]["M3"]["sigma"] == pytest.approx(
        scales.garch_next_sigma_pct(100.0 * y, fit.params, gjr=True) / 100.0)


def test_score_band_membership_uses_abs_z_threshold(tmp_path, capsys):
    _seeded_db(tmp_path).close()
    rec = _freeze(tmp_path)
    base, s3 = rec["base_close"], rec["arms"]["M3"]["sigma"]

    _score(tmp_path, base * (1 + 0.999 * s3))
    line = [l for l in capsys.readouterr().out.splitlines() if l.startswith("M3 ")][0]
    assert line.split()[3] == "True" and line.split()[4] == "True"

    _score(tmp_path, base * (1 + 2.5 * s3))
    line = [l for l in capsys.readouterr().out.splitlines() if l.startswith("M3 ")][0]
    assert line.split()[3] == "False" and line.split()[4] == "False"


def test_score_qlike_matches_spec_formula(tmp_path, capsys):
    _seeded_db(tmp_path).close()
    rec = _freeze(tmp_path)
    base, s0 = rec["base_close"], rec["arms"]["M0"]["sigma"]
    close = base * 1.01
    _score(tmp_path, close)
    out = capsys.readouterr().out
    y = close / base - 1.0
    # 打印保留 6 位小数 → 容差取打印精度，公式本身仍逐位对齐
    assert float([l for l in out.splitlines() if l.startswith("M0 ")][0].split()[5]) \
        == pytest.approx(math.log(s0 * s0) + y * y / (s0 * s0), abs=5e-7)


def test_freeze_records_issued_at_and_predicates(tmp_path):
    _seeded_db(tmp_path).close()
    rec = _freeze(tmp_path)
    assert rec["issued_at_utc"].endswith("+00:00")
    assert rec["issued_at_et"]
    ids = [p["id"] for p in rec["predicates"]]
    assert ids == ["P1", "P2", "P3", "P4", "P5", "P6"]
    # 机械可判的三条必须绑到具体臂与带；其余必须自带规则（不得留空）
    for p in rec["predicates"]:
        if p["check"] == "manual":
            assert p["rule"]
        else:
            assert p["arm"] in rec["arms"]


def test_score_reports_predicate_pass_fail(tmp_path, capsys):
    _seeded_db(tmp_path).close()
    rec = _freeze(tmp_path)
    base, s3 = rec["base_close"], rec["arms"]["M3"]["sigma"]
    # 收盘落在 1σ 内但越过 2σ 上沿之外的构造：用 1.5σ → P1 FAIL、P3 PASS
    _score(tmp_path, base * (1 + 1.5 * s3))
    out = capsys.readouterr().out
    got = {l.strip().split()[0]: l.strip().split()[2] for l in out.splitlines()
           if l.strip().startswith(("P1 ", "P2 ", "P3 "))}
    assert got == {"P1": "FAIL", "P2": "PASS", "P3": "PASS"}


def test_score_flags_close_override_when_row_exists(tmp_path, capsys):
    """库内已有目标日行时给 --close：必须标 --close 而不是「库内」。"""
    conn = _seeded_db(tmp_path)
    conn.close()
    db = tmp_path / "research.db"
    rec = _freeze(tmp_path)
    import sqlite3
    c = sqlite3.connect(db)
    c.execute("INSERT INTO bars_raw VALUES (?,?,?,?,?,?,?,?,?,?)",
              ("SPY", rec["target_date"], 1.0, 2.0, 0.5, 777.0, 1.0e9, "0" * 64,
               "2026-12-13T00:00:00Z", f"{rec['target_date']}T16:05:00-05:00"))
    c.commit(); c.close()
    (tmp_path / "rec.json").write_text(json.dumps(rec), encoding="utf-8")
    br.main(["score", "--db", str(db), "--record", str(tmp_path / "rec.json"),
             "--close", "700.0"])
    out = capsys.readouterr().out
    assert "--close" in out and "库内 bars_raw" not in out
    assert "warning" in out


def test_score_without_target_close_raises(tmp_path):
    _seeded_db(tmp_path).close()
    rec = _freeze(tmp_path)
    (tmp_path / "rec.json").write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(SystemExit):
        br.main(["score", "--db", str(tmp_path / "research.db"),
                 "--record", str(tmp_path / "rec.json")])