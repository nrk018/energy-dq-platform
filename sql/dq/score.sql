# Scoring formula

Weights: critical 4, high 3, medium 2, low 1.

Pass rate = 1 - failed_count / tested_count.
A rule with tested_count 0 does not enter the average.

Column score = sum(pass_rate * weight) / sum(weight) for rules on that column.
Table score = the same for rules on that table.
Run score = sum(table_score * staging_row_count) / sum(staging_row_count).

`dq.pipeline_run.run_score` stores the post-clean run score.
Pre and post pass rates both stay in `dq.rule_result`.
