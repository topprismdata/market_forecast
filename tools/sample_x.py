#!/usr/bin/env python3
"""X 价值密度抽样：20 篇 → 判定可证伪方向主张占比。

用法：
  python3 tools/sample_x.py collect             # 生成空表
  python3 tools/sample_x.py collect --urls f    # 从纯 URL 列表建表（一行一条）
  python3 tools/sample_x.py score <csv>         # 判定并输出裁决
  python3 tools/sample_x.py fill <csv> --idx 3 --target SPY --direction up \
      --horizon 1w --posted 2026-12-12T14:30:00Z

判定口径见 docs/research/x-sample-rubric.json（冻结；改口径须新增版本文件）。
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUBRIC_PATH = ROOT / "docs/research/x-sample-rubric.json"
RUBRIC = json.loads(RUBRIC_PATH.read_text())

FIELDS = ["idx", "url", "posted_at_utc", "target", "direction", "horizon",
          "falsifiable", "realized_1d", "realized_5d", "notes"]
OUT = Path("/tmp/x_sample_20.csv")


def collect(url_file: str | None) -> None:
    urls = Path(url_file).read_text().split() if url_file else [""] * 20
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for i, u in enumerate(urls[:20], 1):
            w.writerow({"idx": i, "url": u})
    print(f"{OUT} — {min(len(urls), 20)} rows")
    print(f"填完后: python3 tools/sample_x.py score {OUT}")


def fill(args: list[str]) -> None:
    path = Path(args[0])
    rest = args[1:]
    kv = {rest[i].lstrip("-"): rest[i + 1] for i in range(0, len(rest) - 1, 2)}
    rows = list(csv.DictReader(open(path)))
    hit = [r for r in rows if r["idx"] == kv["idx"]]
    if not hit:
        raise SystemExit(f"no row idx={kv['idx']}")
    for k, v in kv.items():
        key = "posted_at_utc" if k == "posted" else k
        if key in FIELDS and key != "idx":
            hit[0][key] = v
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"row {kv['idx']} updated")


def is_falsifiable(row: dict) -> tuple[bool, str]:
    missing = [label for key, label in
               (("target", "无标的"), ("direction", "无方向"),
                ("horizon", "无期限"), ("posted_at_utc", "无发布时刻"))
               if not row.get(key, "").strip()]
    return (not missing, ",".join(missing))


def score(path: str) -> int:
    rows = list(csv.DictReader(open(path)))
    n = len(rows)
    counted = [int(r["idx"]) for r in rows if is_falsifiable(r)[0]]
    thr = RUBRIC["decision_rule"]
    print(f"样本数 {n} / 可证伪方向主张 {len(counted)} 篇 {counted}")
    if n < thr["threshold_posts"]:
        print(f"BLOCKED: 样本不足 {thr['threshold_posts']}，先补齐")
        return 2
    if len(counted) < thr["min_falsifiable"]:
        print(f"REJECT: {len(counted)} < {thr['min_falsifiable']} → {thr['if_below']}")
        return 1
    print(f"PASS: {len(counted)} >= {thr['min_falsifiable']} → {thr['if_above']}")
    return 0


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "collect"
    if cmd == "collect":
        collect(argv[3] if len(argv) > 3 and argv[2] == "--urls" else None)
        return 0
    if cmd == "fill":
        fill(argv[2:])
        return 0
    if cmd == "score":
        return score(argv[2])
    print(__doc__)
    return 64


if __name__ == "__main__":
    sys.exit(main(sys.argv))
