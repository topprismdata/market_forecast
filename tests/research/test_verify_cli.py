"""verify_vol_research CLI 的复算门测试（评审整改 I2/I3）：
MISSING / 伪造 verdict / prereg 篡改（sha 自洽）三场景必须 exit 1；
PASS 场景必须写 I3 复算工件且字段齐全。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests" / "research"))

from conftest import _seeded_db  # noqa: E402
from research.verdict import decide  # noqa: E402
from run_walkforward import run  # noqa: E402
from verify_vol_research import main as verify_main  # noqa: E402
from write_prereg import build_prereg, canonical_sha256  # noqa: E402

RUN_ID = "t1"


@pytest.fixture()
def setup(tmp_path):
    conn = _seeded_db(tmp_path)
    p = build_prereg(conn, "2026-12-13")
    p["windows"] = p["windows"][:2]
    p["prereg_sha256"] = canonical_sha256(p)
    prereg_path = tmp_path / "prereg.json"
    prereg_path.write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    return conn, p, prereg_path


def _argv(tmp_path, prereg_path):
    return ["--db", str(tmp_path / "research.db"),
            "--prereg", str(prereg_path),
            "--artifact-dir", str(tmp_path / "artifacts"),
            "--run-id", RUN_ID, "--track", "SCALE"]


def test_missing_verdict_row_fails(tmp_path, setup, capsys):
    """只 run 不 decide → MISSING → exit 1，且不写工件。"""
    conn, p, prereg_path = setup
    run(conn, p, RUN_ID, skip_positive_control=True)
    assert verify_main(_argv(tmp_path, prereg_path)) == 1
    out = capsys.readouterr().out
    assert "MISSING verdict row" in out
    assert not (tmp_path / "artifacts" /
                f"volatility-walkforward-run-{RUN_ID}.json").exists()


def test_forged_verdict_mismatch(tmp_path, setup, capsys):
    """SQL 直插伪造 verdict（触发器只禁 UPDATE/DELETE）→ 复算不符 → exit 1。"""
    conn, p, prereg_path = setup
    run(conn, p, RUN_ID, skip_positive_control=True)
    conn.execute(
        "INSERT INTO verdict VALUES (?,?,?,?,?,?,?,?,?,?)",
        ("SCALE", RUN_ID, "0" * 64, "GAIN", "M3", 1.23, 0.0, 0.0,
         '{"win_rate": 0.5, "per_window": {}}', "2026-12-13T00:00:00+00:00"))
    conn.commit()
    assert verify_main(_argv(tmp_path, prereg_path)) == 1
    assert "MISMATCH track=SCALE" in capsys.readouterr().out


def test_tampered_prereg_with_selfconsistent_sha(tmp_path, setup, capsys):
    """改 prereg 文件后把 sha 重算写回（sha 自洽）→ 仍与 verdict 行不符 → exit 1。

    只加一个对 evaluate 惰性的键，确保报错仅来自 prereg_sha256 比对。
    """
    conn, p, prereg_path = setup
    run(conn, p, RUN_ID, skip_positive_control=True)
    decide(conn, RUN_ID, p, "SCALE")
    tampered = json.loads(prereg_path.read_text(encoding="utf-8"))
    tampered["tamper"] = True
    tampered["prereg_sha256"] = canonical_sha256(
        {k: v for k, v in tampered.items() if k != "prereg_sha256"})
    prereg_path.write_text(json.dumps(tampered, ensure_ascii=False), encoding="utf-8")
    assert verify_main(_argv(tmp_path, prereg_path)) == 1
    out = capsys.readouterr().out
    assert "MISMATCH track=SCALE" in out and "prereg_sha256" in out


def test_pass_writes_artifact(tmp_path, setup, capsys):
    """run + decide → exit 0，且 I3 工件字段齐全、sha 与预注册一致。"""
    conn, p, prereg_path = setup
    run(conn, p, RUN_ID, skip_positive_control=True)
    decide(conn, RUN_ID, p, "SCALE")
    assert verify_main(_argv(tmp_path, prereg_path)) == 0
    out = capsys.readouterr().out
    assert "OK track=SCALE" in out and "OK: verdict reproduced" in out
    art = json.loads((tmp_path / "artifacts" /
                      f"volatility-walkforward-run-{RUN_ID}.json")
                     .read_text(encoding="utf-8"))
    assert art["run_id"] == RUN_ID and art["track"] == "SCALE"
    assert art["verdict"] in ("GAIN", "NO_GAIN", "INSUFFICIENT_EVIDENCE")
    assert set(art["means"]) == {"M0", "M1", "M2", "M3"}
    assert set(art["per_window"]) == {w["window_id"] for w in p["windows"]}
    assert isinstance(art["win_rate"], float)
    assert art["calibration_slope"] is None          # SCALE 轨无校准斜率
    assert art["n"] > 0
    assert art["ci"]["lo"] <= art["ci"]["hi"]
    assert art["prereg_sha256"] == p["prereg_sha256"]
    assert art["windows"] == p["windows"]