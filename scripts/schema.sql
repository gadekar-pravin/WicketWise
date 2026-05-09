-- BigQuery DDL for WicketWise cricket data tables.
-- Placeholders {PROJECT} and {DATASET} are substituted at runtime by seed_bq.py.

-- 1. matches
CREATE TABLE IF NOT EXISTS `{PROJECT}.{DATASET}.matches` (
  match_id          STRING    NOT NULL,
  team_1            STRING    NOT NULL,
  team_2            STRING    NOT NULL,
  date              DATE      NOT NULL,
  venue             STRING    NOT NULL,
  match_type        STRING    NOT NULL,
  winner            STRING    NOT NULL,
  loser             STRING    NOT NULL,
  winning_margin    STRING    NOT NULL,
  toss_winner       STRING    NOT NULL,
  toss_decision     STRING    NOT NULL,
  player_of_match   STRING,
  storyline_tags    ARRAY<STRING>,
  description       STRING    NOT NULL,
  innings_1_total   STRING    NOT NULL,
  innings_2_total   STRING    NOT NULL
);

-- 2. innings_progression
CREATE TABLE IF NOT EXISTS `{PROJECT}.{DATASET}.innings_progression` (
  match_id        STRING    NOT NULL,
  innings_number  INT64     NOT NULL,
  over            INT64     NOT NULL,
  runs            INT64     NOT NULL,
  cumulative      INT64     NOT NULL,
  wickets         INT64     NOT NULL,
  run_rate        FLOAT64
);

-- 3. phase_stats
CREATE TABLE IF NOT EXISTS `{PROJECT}.{DATASET}.phase_stats` (
  match_id        STRING    NOT NULL,
  innings_number  INT64     NOT NULL,
  phase           STRING    NOT NULL,
  overs           STRING    NOT NULL,
  runs            INT64     NOT NULL,
  wickets         INT64     NOT NULL,
  run_rate        FLOAT64   NOT NULL,
  boundaries      INT64     NOT NULL,
  sixes           INT64     NOT NULL,
  dot_ball_pct    FLOAT64   NOT NULL
);

-- 4. partnerships
CREATE TABLE IF NOT EXISTS `{PROJECT}.{DATASET}.partnerships` (
  match_id          STRING    NOT NULL,
  innings_number    INT64     NOT NULL,
  wicket_number     INT64     NOT NULL,
  batter_1          STRING    NOT NULL,
  batter_2          STRING    NOT NULL,
  runs              INT64     NOT NULL,
  balls             INT64     NOT NULL,
  run_rate          FLOAT64   NOT NULL,
  contribution_pct  FLOAT64   NOT NULL
);

-- 5. bowling_matchups
CREATE TABLE IF NOT EXISTS `{PROJECT}.{DATASET}.bowling_matchups` (
  match_id        STRING    NOT NULL,
  innings_number  INT64     NOT NULL,
  bowler          STRING    NOT NULL,
  batter          STRING    NOT NULL,
  balls           INT64     NOT NULL,
  runs_conceded   INT64     NOT NULL,
  wickets         INT64     NOT NULL,
  dot_balls       INT64     NOT NULL,
  economy         FLOAT64   NOT NULL
);

-- 6. extras
CREATE TABLE IF NOT EXISTS `{PROJECT}.{DATASET}.extras` (
  match_id        STRING    NOT NULL,
  innings_number  INT64     NOT NULL,
  total_extras    INT64     NOT NULL,
  wides           INT64     NOT NULL,
  no_balls        INT64     NOT NULL,
  byes            INT64     NOT NULL,
  leg_byes        INT64     NOT NULL,
  penalty         INT64     NOT NULL
);

-- 7. pivot_candidates
CREATE TABLE IF NOT EXISTS `{PROJECT}.{DATASET}.pivot_candidates` (
  match_id              STRING          NOT NULL,
  pivot_id              STRING          NOT NULL,
  over_or_ball          STRING          NOT NULL,
  innings_number        INT64           NOT NULL,
  actual_event          STRING          NOT NULL,
  state_before          STRING          NOT NULL,
  state_after           STRING          NOT NULL,
  match_control_swing   FLOAT64         NOT NULL,
  pivot_severity        FLOAT64         NOT NULL,
  score_pressure_change STRING          NOT NULL,
  why_it_mattered       STRING          NOT NULL,
  evidence_indicators   ARRAY<STRING>
);
