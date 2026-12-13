"""采样裁决工具的判据测试：三条分支必须各归各位，阈值边界不许漂。"""
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "sample_x.py"
FIELDS = "idx,url,posted_at_utc,target,direction,horizon,falsifiable,realized_1d,realized_5d,notes"


def write(tmp_path, n_rows, n_filled):
    p = tmp_path / "s.csv"
    with p.open("w", newline="") as f:
        f.write(FIELDS + "\n")
        for i in range(1, n_rows + 1):
            filled = i <= n_filled
            f.write(",".join([
                str(i), "", "2026-12-12T14:00:00Z" if filled else "",
                "SPY" if filled else "", "up" if filled else "",
                "1w" if filled else "", "", "", "", "",
            ]) + "\n")
    return p


def run(p):
    return subprocess.run([sys.executable, str(TOOL), "score", str(p)],
                          capture_output=True, text=True).returncode


def test_pass_at_threshold(tmp_path):
    assert run(write(tmp_path, 20, 6)) == 0


def test_reject_below_threshold(tmp_path):
    assert run(write(tmp_path, 20, 5)) == 1


def test_blocked_when_sample_too_small(tmp_path):
    assert run(write(tmp_path, 8, 6)) == 2


def test_missing_posted_time_is_not_falsifiable(tmp_path):
    p = write(tmp_path, 20, 6)
    rows = list(csv.DictReader(p.open()))
    for r in rows[:6]:
        r["posted_at_utc"] = ""
    with p.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    assert run(p) == 1
