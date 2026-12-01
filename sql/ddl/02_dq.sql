CREATE TABLE IF NOT EXISTS dq.pipeline_run (
  run_id           bigserial PRIMARY KEY,
  started_at       timestamptz NOT NULL DEFAULT now(),
  finished_at      timestamptz,
  status           text NOT NULL CHECK (status IN ('running', 'success', 'failed')),
  git_sha          text,
  subset_file      text,
  rows_raw         jsonb,
  rows_staging     jsonb,
  rows_quarantine  bigint,
  rows_fact        bigint,
  rules_executed   integer,
  run_score        numeric,
  post_run_score   numeric,
  duration_seconds numeric,
  error_message    text
);

CREATE TABLE IF NOT EXISTS dq.rule_result (
  result_id    bigserial PRIMARY KEY,
  run_id       bigint NOT NULL REFERENCES dq.pipeline_run (run_id),
  rule_id      text NOT NULL,
  stage        text NOT NULL CHECK (stage IN ('pre', 'post')),
  table_name   text NOT NULL,
  column_name  text NOT NULL,
  severity     text NOT NULL CHECK (severity IN ('critical', 'high', 'medium', 'low')),
  tested_count bigint NOT NULL,
  failed_count bigint NOT NULL,
  pass_rate    numeric,
  UNIQUE (run_id, rule_id, stage, column_name)
);

CREATE TABLE IF NOT EXISTS dq.column_score (
  run_id      bigint NOT NULL REFERENCES dq.pipeline_run (run_id),
  stage       text NOT NULL,
  table_name  text NOT NULL,
  column_name text NOT NULL,
  score       numeric,
  PRIMARY KEY (run_id, stage, table_name, column_name)
);

CREATE TABLE IF NOT EXISTS dq.table_score (
  run_id     bigint NOT NULL REFERENCES dq.pipeline_run (run_id),
  stage      text NOT NULL,
  table_name text NOT NULL,
  score      numeric,
  row_count  bigint NOT NULL,
  PRIMARY KEY (run_id, stage, table_name)
);

CREATE TABLE IF NOT EXISTS dq.quarantine (
  quarantine_id   bigserial PRIMARY KEY,
  run_id          bigint NOT NULL REFERENCES dq.pipeline_run (run_id),
  rule_id         text NOT NULL,
  table_name      text NOT NULL,
  building_id     text,
  timestamp_local timestamp,
  column_name     text,
  original_value  text,
  reason          text NOT NULL
);

CREATE INDEX IF NOT EXISTS quarantine_run_rule_idx
  ON dq.quarantine (run_id, rule_id);

CREATE TABLE IF NOT EXISTS dq.gap_log (
  run_id          bigint NOT NULL REFERENCES dq.pipeline_run (run_id),
  rule_id         text NOT NULL,
  site_id         text,
  building_id     text,
  timestamp_local timestamp
);
