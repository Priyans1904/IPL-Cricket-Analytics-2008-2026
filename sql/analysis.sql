-- MySQL 8; run statements individually. Regulation deliveries exclude super overs.
-- 01. Most runs
SELECT * FROM batting_totals ORDER BY runs DESC LIMIT 20;
-- 02. Highest batting averages (minimum 20 dismissals)
SELECT b.batter,b.runs,x.dismissals,ROUND(b.runs/NULLIF(x.dismissals,0),2) average
FROM batting_totals b JOIN batting_dismissals x ON x.player_out=b.batter
WHERE x.dismissals>=20 ORDER BY average DESC LIMIT 20;
-- 03. Highest strike rates (minimum 200 balls)
SELECT batter,runs,balls,ROUND(100*runs/NULLIF(balls,0),2) strike_rate
FROM batting_totals WHERE balls>=200 ORDER BY strike_rate DESC LIMIT 20;
-- 04. Most boundaries
SELECT batter,fours,sixes,fours+sixes boundaries FROM batting_totals ORDER BY boundaries DESC LIMIT 20;
-- 05. Most sixes
SELECT batter,sixes FROM batting_totals ORDER BY sixes DESC LIMIT 20;
-- 06. Highest innings scores
SELECT match_id,innings,batter,SUM(batter_runs) runs
FROM fact_delivery GROUP BY match_id,innings,batter ORDER BY runs DESC LIMIT 20;
-- 07. Most bowler wickets
SELECT * FROM bowling_wickets ORDER BY wickets DESC LIMIT 20;
-- 08. Best bowling economy (minimum 300 legal balls)
SELECT bowler,runs_conceded,legal_balls,ROUND(6*runs_conceded/NULLIF(legal_balls,0),2) economy
FROM bowling_totals WHERE legal_balls>=300 ORDER BY economy LIMIT 20;
-- 09. Best bowling average (minimum 20 wickets)
SELECT b.bowler,b.runs_conceded,w.wickets,ROUND(b.runs_conceded/NULLIF(w.wickets,0),2) average
FROM bowling_totals b JOIN bowling_wickets w ON b.bowler=w.bowler
WHERE w.wickets>=20 ORDER BY average LIMIT 20;
-- 10. Best bowling strike rate
SELECT b.bowler,b.legal_balls,w.wickets,ROUND(b.legal_balls/NULLIF(w.wickets,0),2) balls_per_wicket
FROM bowling_totals b JOIN bowling_wickets w ON b.bowler=w.bowler
WHERE w.wickets>=20 ORDER BY balls_per_wicket LIMIT 20;
-- 11. Champions only where source identifies a final; absence means unknown.
SELECT season,winner,match_id,stage FROM matches WHERE LOWER(stage)='final' AND winner IS NOT NULL ORDER BY season;
-- 12. Matches per season; not evidence of full coverage
SELECT season,COUNT(*) matches FROM matches GROUP BY season ORDER BY season;
-- 13. Runs per season
SELECT season,SUM(total_runs) delivery_runs FROM fact_delivery GROUP BY season ORDER BY season;
-- 14. Team match and win counts (decided matches denominator)
WITH participation AS (
 SELECT match_id,team1 team,winner FROM matches UNION ALL
 SELECT match_id,team2 team,winner FROM matches
) SELECT team,COUNT(*) matches,COUNT(winner) decided,COALESCE(SUM(team=winner),0) wins,
 ROUND(100*COALESCE(SUM(team=winner),0)/NULLIF(COUNT(winner),0),2) win_pct
FROM participation GROUP BY team ORDER BY wins DESC;
-- 15. Venue innings totals
SELECT m.venue,COUNT(*) innings,ROUND(AVG(i.total_runs),2) average_innings_runs
FROM innings i JOIN matches m USING(match_id)
WHERE i.super_over=0 AND m.venue IS NOT NULL GROUP BY m.venue HAVING COUNT(*)>=10 ORDER BY average_innings_runs DESC;
-- 16. Toss decision and toss winner's match win rate
SELECT toss_decision,COUNT(*) decided,SUM(toss_winner=winner) wins,
 ROUND(100*SUM(toss_winner=winner)/COUNT(*),2) win_pct
FROM matches WHERE toss_winner IS NOT NULL AND winner IS NOT NULL
GROUP BY toss_decision;
-- 17. Successful chases by season
SELECT m.season,COUNT(*) decided,SUM(i.batting_team=m.winner) chasing_wins,
 ROUND(100*SUM(i.batting_team=m.winner)/COUNT(*),2) chase_win_pct
FROM matches m JOIN innings i USING(match_id)
WHERE i.innings=2 AND i.super_over=0 AND m.winner IS NOT NULL AND m.result='win' GROUP BY m.season ORDER BY m.season;
-- 18. Batting first versus chasing wins, same denominator as query 17
SELECT CASE WHEN i.batting_team=m.winner THEN 'chasing' ELSE 'other team' END winner_role,COUNT(*) wins
FROM matches m JOIN innings i USING(match_id)
WHERE i.innings=2 AND i.super_over=0 AND m.winner IS NOT NULL AND m.result='win' GROUP BY winner_role;
-- 19. Death over batting
SELECT batter,SUM(batter_runs) runs,SUM(batter_ball) balls,
 ROUND(100*SUM(batter_runs)/NULLIF(SUM(batter_ball),0),2) strike_rate
FROM fact_delivery WHERE over_number BETWEEN 16 AND 20
GROUP BY batter HAVING balls>=100 ORDER BY strike_rate DESC LIMIT 20;
-- 20. Death over bowling
SELECT bowler,SUM(bowler_runs) runs,SUM(legal_ball) balls,
 ROUND(6*SUM(bowler_runs)/NULLIF(SUM(legal_ball),0),2) economy
FROM fact_delivery WHERE over_number BETWEEN 16 AND 20
GROUP BY bowler HAVING balls>=120 ORDER BY economy LIMIT 20;
-- 21. Powerplay, middle and death rates
SELECT CASE WHEN over_number<=6 THEN 'powerplay' WHEN over_number<=15 THEN 'middle'
 WHEN over_number<=20 THEN 'death' ELSE 'beyond 20' END phase,
 SUM(total_runs) runs,SUM(legal_ball) balls,ROUND(6*SUM(total_runs)/NULLIF(SUM(legal_ball),0),2) run_rate
FROM fact_delivery GROUP BY phase;
-- 22. Head-to-head results from each team's perspective
WITH p AS (
 SELECT team1 team,team2 opponent,winner FROM matches UNION ALL
 SELECT team2,team1,winner FROM matches
) SELECT team,opponent,COUNT(*) matches,COUNT(winner) decided,COALESCE(SUM(team=winner),0) wins
FROM p GROUP BY team,opponent ORDER BY matches DESC;
-- 23. Team venue results (descriptive, not proof of home advantage)
WITH p AS (
 SELECT venue,team1 team,winner FROM matches UNION ALL
 SELECT venue,team2,winner FROM matches
) SELECT venue,team,COUNT(*) matches,COUNT(winner) decided,COALESCE(SUM(team=winner),0) wins
FROM p WHERE venue IS NOT NULL GROUP BY venue,team HAVING matches>=5 ORDER BY matches DESC;
-- 24. Season batting rankings
WITH r AS (SELECT season,batter,SUM(batter_runs) runs FROM fact_delivery GROUP BY season,batter)
SELECT season,batter,runs,DENSE_RANK() OVER(PARTITION BY season ORDER BY runs DESC) ranking FROM r;
-- 25. Season wicket rankings
WITH r AS (SELECT d.season,d.bowler,SUM(w.bowler_wicket) wickets FROM fact_delivery d
 JOIN wickets w USING(match_id,innings,delivery_seq) GROUP BY d.season,d.bowler)
SELECT season,bowler,wickets,DENSE_RANK() OVER(PARTITION BY season ORDER BY wickets DESC) ranking FROM r;
-- 26. Player innings consistency; sample standard deviation requires two innings
WITH p AS (SELECT match_id,innings,batter,SUM(batter_runs) runs FROM fact_delivery GROUP BY match_id,innings,batter)
SELECT batter,COUNT(*) innings,ROUND(AVG(runs),2) mean_runs,ROUND(STDDEV_SAMP(runs),2) sd_runs
FROM p GROUP BY batter HAVING innings>=10 ORDER BY mean_runs DESC;
-- 27. Over-wise scoring
SELECT over_number,SUM(total_runs) runs,SUM(legal_ball) legal_balls,
 ROUND(6*SUM(total_runs)/NULLIF(SUM(legal_ball),0),2) run_rate
FROM fact_delivery GROUP BY over_number ORDER BY over_number;
-- 28. Player comparison: replace the example names with real source names
SELECT batter,runs,balls,ROUND(100*runs/NULLIF(balls,0),2) strike_rate
FROM batting_totals WHERE batter IN ('Player A','Player B');
-- 29. Highest team innings totals, including innings penalties
SELECT m.season,i.match_id,i.innings,i.batting_team,i.total_runs,i.legal_balls
FROM innings i JOIN matches m USING(match_id) WHERE i.super_over=0 ORDER BY i.total_runs DESC LIMIT 20;
-- 30. Wicket types and bowler-credit eligibility
SELECT kind,bowler_wicket,COUNT(*) events FROM wickets GROUP BY kind,bowler_wicket ORDER BY events DESC;
-- 31. Boundary rate by season
SELECT season,SUM(boundary_four) fours,SUM(boundary_six) sixes,SUM(batter_ball) balls,
 ROUND(100*(SUM(boundary_four)+SUM(boundary_six))/NULLIF(SUM(batter_ball),0),2) boundary_pct
FROM fact_delivery GROUP BY season ORDER BY season;
-- 32. No-result and tie counts
SELECT season,result,COUNT(*) matches FROM matches GROUP BY season,result ORDER BY season,result;
