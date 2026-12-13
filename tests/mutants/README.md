# 变异体（证明门非空转）

每个文件 = 从 `src/ledger/` 去掉一道守门后的版本。`run_mutants.sh` 用它对全套测试跑一遍，
每个变异体**必须**至少被一个测试抓到（CAUGHT）；任何 SURVIVED 都说明对应测试在空转。

| 变异体 | 去掉的守门 | 期望被抓的测试 |
|---|---|---|
| m1_no_cutoff.py | 发布时点窗口（DAILY_PRE/EVENT_POST 各自） | T3 全部 |
| m2_no_revision_scope.py | 修订必须同 target_key + 同族 | T4 revision_must_share |
| m3_no_gap_check.py | 结算窗口缺口检查 | T6 gap / T7 orphan |
| m4_no_lookahead.py | target_date 必须晚于已知会话 | no_lookahead |
| m5_mix_families.py | 评分按 family 过滤 | T5 never_mix |
| m6_no_immutable_trigger.sql | forecast_ledger 禁 UPDATE 触发器 | T2 update rejected |
