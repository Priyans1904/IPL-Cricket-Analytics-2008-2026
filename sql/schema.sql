-- MySQL 8; run in a database you have created and selected.
-- Do not run this script against a database containing tables to keep.
CREATE TABLE IF NOT EXISTS seasons (season INT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS teams (team VARCHAR(200) PRIMARY KEY);
CREATE TABLE IF NOT EXISTS players (player VARCHAR(200) PRIMARY KEY);
CREATE TABLE IF NOT EXISTS venues (venue VARCHAR(250) PRIMARY KEY);
CREATE TABLE IF NOT EXISTS matches (
  match_id VARCHAR(40) PRIMARY KEY, season INT NOT NULL, match_date DATE NOT NULL,
  team1 VARCHAR(200) NOT NULL, team2 VARCHAR(200) NOT NULL,
  venue VARCHAR(250), toss_winner VARCHAR(200), toss_decision VARCHAR(20),
  winner VARCHAR(200), result VARCHAR(40), stage VARCHAR(100),
  FOREIGN KEY (season) REFERENCES seasons(season),
  FOREIGN KEY (team1) REFERENCES teams(team),
  FOREIGN KEY (team2) REFERENCES teams(team),
  FOREIGN KEY (venue) REFERENCES venues(venue),
  FOREIGN KEY (toss_winner) REFERENCES teams(team),
  FOREIGN KEY (winner) REFERENCES teams(team),
  INDEX ix_match_season (season), INDEX ix_match_venue (venue)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS innings (
  match_id VARCHAR(40) NOT NULL, innings INT NOT NULL, batting_team VARCHAR(200) NOT NULL,
  bowling_team VARCHAR(200) NOT NULL, super_over TINYINT NOT NULL,
  penalty_pre INT NOT NULL, penalty_post INT NOT NULL,
  total_runs INT NOT NULL, legal_balls INT NOT NULL,
  PRIMARY KEY (match_id, innings),
  FOREIGN KEY (match_id) REFERENCES matches(match_id),
  FOREIGN KEY (batting_team) REFERENCES teams(team),
  FOREIGN KEY (bowling_team) REFERENCES teams(team)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS deliveries (
  match_id VARCHAR(40) NOT NULL, innings INT NOT NULL, delivery_seq INT NOT NULL,
  season INT NOT NULL, over_number INT NOT NULL, batting_team VARCHAR(200) NOT NULL,
  bowling_team VARCHAR(200) NOT NULL, batter VARCHAR(200) NOT NULL, bowler VARCHAR(200) NOT NULL,
  super_over TINYINT NOT NULL, batter_runs INT NOT NULL, extras INT NOT NULL,
  total_runs INT NOT NULL, wides INT NOT NULL, noballs INT NOT NULL,
  byes INT NOT NULL, legbyes INT NOT NULL, penalty INT NOT NULL,
  legal_ball TINYINT NOT NULL, batter_ball TINYINT NOT NULL, bowler_runs INT NOT NULL,
  boundary_four TINYINT NOT NULL, boundary_six TINYINT NOT NULL,
  PRIMARY KEY (match_id, innings, delivery_seq),
  FOREIGN KEY (match_id, innings) REFERENCES innings(match_id, innings),
  FOREIGN KEY (season) REFERENCES seasons(season),
  FOREIGN KEY (batting_team) REFERENCES teams(team),
  FOREIGN KEY (bowling_team) REFERENCES teams(team),
  FOREIGN KEY (batter) REFERENCES players(player),
  FOREIGN KEY (bowler) REFERENCES players(player),
  INDEX ix_delivery_batter (batter), INDEX ix_delivery_bowler (bowler),
  INDEX ix_delivery_season_over (season, over_number)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS wickets (
  match_id VARCHAR(40) NOT NULL, innings INT NOT NULL, delivery_seq INT NOT NULL,
  wicket_seq INT NOT NULL, player_out VARCHAR(200) NOT NULL, kind VARCHAR(50) NOT NULL,
  bowler_wicket TINYINT NOT NULL, dismissal TINYINT NOT NULL,
  PRIMARY KEY (match_id, innings, delivery_seq, wicket_seq),
  FOREIGN KEY (match_id, innings, delivery_seq) REFERENCES deliveries(match_id, innings, delivery_seq),
  FOREIGN KEY (player_out) REFERENCES players(player), INDEX ix_wicket_player (player_out)
) ENGINE=InnoDB;

-- A raw staging envelope for externally supplied records; production loader uses
-- validated pipeline CSVs in a single transaction rather than this optional table.
CREATE TABLE IF NOT EXISTS staging_records (
  batch_id VARCHAR(64) NOT NULL, source_name VARCHAR(255) NOT NULL,
  `row_number` BIGINT NOT NULL, payload JSON NOT NULL,
  PRIMARY KEY (batch_id, source_name, `row_number`)
) ENGINE=InnoDB;

CREATE OR REPLACE VIEW fact_delivery AS SELECT * FROM deliveries WHERE super_over = 0;
CREATE OR REPLACE VIEW fact_match AS SELECT * FROM matches;
CREATE OR REPLACE VIEW batting_totals AS
SELECT batter, SUM(batter_runs) runs, SUM(batter_ball) balls,
       SUM(boundary_four) fours, SUM(boundary_six) sixes, COUNT(DISTINCT match_id) matches
FROM fact_delivery GROUP BY batter;
CREATE OR REPLACE VIEW batting_dismissals AS
SELECT w.player_out, SUM(w.dismissal) dismissals
FROM wickets w JOIN fact_delivery d USING (match_id, innings, delivery_seq)
GROUP BY w.player_out;
CREATE OR REPLACE VIEW bowling_totals AS
SELECT bowler, SUM(bowler_runs) runs_conceded, SUM(legal_ball) legal_balls,
       COUNT(DISTINCT match_id) matches
FROM fact_delivery GROUP BY bowler;
CREATE OR REPLACE VIEW bowling_wickets AS
SELECT d.bowler, SUM(w.bowler_wicket) wickets
FROM wickets w JOIN fact_delivery d USING (match_id, innings, delivery_seq)
GROUP BY d.bowler;
