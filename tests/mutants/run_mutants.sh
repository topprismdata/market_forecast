#!/usr/bin/env bash
# 用变异体跑全套测试：每个变异体必须被抓到。用法：bash tests/mutants/run_mutants.sh
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
fail=0

report() { printf '%-28s %s\n' "$1" "$2"; }

for mut in "$ROOT"/tests/mutants/m?_*.py; do
  name="$(basename "$mut")"
  rm -rf "$WORK/p"; cp -r "$ROOT" "$WORK/p"
  cp "$mut" "$WORK/p/src/ledger/ledger.py"
  if (cd "$WORK/p" && python3 -m pytest tests/test_ledger.py -q >/dev/null 2>&1); then
    report "$name" "SURVIVED  <-- 门是假的"; fail=1
  else
    report "$name" "CAUGHT"
  fi
done

for mut in "$ROOT"/tests/mutants/m?_*.sql; do
  name="$(basename "$mut")"
  rm -rf "$WORK/p"; cp -r "$ROOT" "$WORK/p"
  cp "$mut" "$WORK/p/src/ledger/schema.sql"
  if (cd "$WORK/p" && python3 -m pytest tests/test_ledger.py -q >/dev/null 2>&1); then
    report "$name" "SURVIVED  <-- 门是假的"; fail=1
  else
    report "$name" "CAUGHT"
  fi
done

# 对照组：未变异的副本必须全绿，否则上面的 CAUGHT 可能是基础设施坏了
rm -rf "$WORK/p"; cp -r "$ROOT" "$WORK/p"
if (cd "$WORK/p" && python3 -m pytest tests/test_ledger.py -q >/dev/null 2>&1); then
  report "control (unmutated)" "GREEN (as required)"
else
  report "control (unmutated)" "RED <-- 变异测试结论无效"; fail=1
fi

exit $fail
