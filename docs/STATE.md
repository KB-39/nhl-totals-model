# docs/STATE.md
# NHL TOTALS MODEL - STATE

- **PURPOSE:** Pure pregame total-goals prediction. No odds, no sportsbooks, no betting.
- **STATUS:** Active, free data only (NHL API, MoneyPuck, Daily Faceoff).
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (treated as spent; judge new ideas on forward data).
- **TARGET:** Total goals in regulation + OT. The shootout winner's goal is NOT included (MoneyPuck data has ~7% tied games).

### MODEL
- Ridge regression on rolling 5v5 flurry-adjusted xG for/against (20-game rolling blended with season-to-date), trained on 2021+.
- Over/under probabilities come from the empirical total-goals distribution (training games), exponentially tilted so its mean equals fair_total.

### HOLDOUT RESULTS (2,840 games)
- Model RMSE 2.3113 vs trailing-season baseline 2.3187 (0.32% better, 95% CI 0.09% to 0.55%).
- Correlation 0.066. Prediction SD about 0.15 goals. Slope of actual on predicted about 1.02.

### NEXT STEPS
1. Forward log: save each pregame prediction once before puck drop, then score against actual totals.
2. Test candidate features (goalie, special teams, rest/back-to-back, score-adjusted xG) by holdout RMSE gain.
3. Goalie data is collected but not yet used in the model.
