CREATE TABLE IF NOT EXISTS dq.pipeline_run (
  run_id           bigserial PRIMARY KEY,
  started_at       timestamptz NOT NULL DEFAULT now(),
  finished_at      timestamptz,
  status           text NOT NULL CHECK (status IN ('running','success','failed')),
  git_sha          text,
  subset_file      text,
  rows_raw         jsonb,
  rows_staging     jsonb,
  rows_quarantine  bigint,
  rows_fact        bigint,
  rules_executed   integer,
  run_score        numeric,
  duration_seconds numeric,
  error_message    text
);

CREATE TABLE IF NOT EXISTS dq.rule_result (
  result_id     bigserial PRIMARY KEY,
  run_id        bigint NOT NULL REFERENCES dq.pipeline_run (run_id),
  rule_id       text NOT NULL,
  rule_name     text NOT NULL,
  dimension     text NOT NULL,
  table_name    text NOT NULL,
  column_name   text NOT NULL,
  severity      text NOT NULL CHECK (severity IN ('critical','high','medium','low')),
  weight        integer NOT NULL,
  stage         text NOT NULL CHECK (stage IN ('pre','post')),
  tested_count  bigint NOT NULL,
  failed_count  bigint NOT NULL,
  pass_rate     numeric,
  disposition   text NOT NULL
);

CREATE INDEX IF NOT EXISTS rule_result_run_rule
  ON dq.rule_result (run_id, rule_id);

CREATE TABLE IF NOT EXISTS dq.quarantine (
  quarantine_id   bigserial PRIMARY KEY,
  run_id          bigint NOT NULL REFERENCES dq.pipeline_run (run_id),
  rule_id         text NOT NULL,
  severity        text NOT NULL,
  table_name      text NOT NULL,
  building_id     text,
  site_id         text,
  timestamp_local timestamp,
  column_name     text,
  original_value  text,
  detail          text
);

CREATE INDEX IF NOT EXISTS quarantine_run
  ON dq.quarantine (run_id, severity);

CREATE TABLE IF NOT EXISTS dq.column_score (
  run_id      bigint NOT NULL REFERENCES dq.pipeline_run (run_id),
  stage       text NOT NULL,
  table_name  text NOT NULL,
  column_name text NOT NULL,
  score       numeric NOT NULL,
  rule_count  integer NOT NULL,
  PRIMARY KEY (run_id, stage, table_name, column_name)
);

CREATE TABLE IF NOT EXISTS dq.table_score (
  run_id      bigint NOT NULL REFERENCES dq.pipeline_run (run_id),
  stage       text NOT NULL,
  table_name  text NOT NULL,
  score       numeric NOT NULL,
  row_weight  bigint NOT NULL,
  PRIMARY KEY (run_id, stage, table_name)
);
