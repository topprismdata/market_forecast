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
| m7_no_production_filter.py | score() 的 is_production=1 过滤（影子模型可污染正式评分） | T1 shadow_does_not_pollute_production_score |
| m8_stored_seq_only.py | expected_sessions 的 OFFICIAL/DERIVED 日历路径（退回纯已落库序列，缺口不可见） | T7 orphan_is_distinguishable_from_pending（conn2 DERIVED 段）/ T7 partition |
| m9_no_calendar_none_guard.py | record_outcome 的 calendar NONE 前置（表外年份静默回落已落库序列） | T7 calendar_none_record_outcome_rejected |
| m10_no_table_tail_guard.py | expected_sessions 表尾守卫（len(derived)<h 时复活「已落库序列」回落） | SURVIVED（死分支，无测试可达）：窗口长 4h+30 日历日 ≈ 2.86h+21 个交易日，表内任何窗口必然 ≥h 个会话；逼近表尾时窗口溢出表外，nyse_sessions 自己抛 calendar out of range。守卫保留以防未来窗口长度改动复活该分支；见 run_mutants.sh documented_survived() |
