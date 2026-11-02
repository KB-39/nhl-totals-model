# docs/STATE.md
# NHL TOTALS MODEL - STATE

- **PURPOSE:** Pure pregame total-goals prediction. No odds, no sportsbooks, no betting.
- **STATUS:** Active, free data only (NHL API, MoneyPuck, Daily Faceoff). MODEL FROZEN while the forward log collects games.
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (spent; judge new ideas on forward data).
- **TARGET:** Total goals in regulation + OT. The shootout winner's goal is NOT included (MoneyPuck data has ~7% tied games).

### MODEL
- Ridge regression (alpha 1.0), trained on 2021+, 8 features: rolling 5v5 score-venue-adjusted xG for/against plus rolling special-teams xG for/against (all-situations minus 5v5), 20-game rolling blended with season-to-date.
- Over/under probabilities come from the empirical total-goals distribution (training games), exponentially tilted so its mean equals fair_total.

### HOLDOUT RESULTS (2,850 games)
- Model RMSE 2.3098 vs trailing-season baseline 2.3176 (0.33% better, 95% CI 0.07% to 0.6%).
- Correlation 0.069. Prediction SD about 0.15 goals.
- Special-teams features added nothing: 4-feature RMSE 2.3097 vs 8-feature 2.3098 (difference CI includes 0).
- Ranking signal: games in the high third of fair_total went over 5.5 in 60.1% vs 51.7% in the low third (+8.4 points, CI +3.7 to +12.8).

### FORWARD TRACKING
- forward_log.py saves each game's prediction once on game day before puck drop (data/predictions_log.csv); reports/forward_scorecard.md scores it.
- Do not judge the model until about 300 scored games (roughly 6 weeks from 2026-11-01).

### NEXT STEPS
1. Wait for 300+ scored games with no model edits.
2. Then test goalie and rest/back-to-back features on the holdout, and keep only what improves RMSE with a CI that excludes zero.
