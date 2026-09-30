# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** 1 (Historical Audit) -> COMPLETE
- **STATUS:** Ready for Phase 2
- **MODE:** PAPER
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (PERMANENTLY LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net, excluding shootout.

### DATA SOURCES
- **NHL API:** GREEN. (Historical `v1/score/{date}` verified).
- **Odds API:** GREEN. (Budget: 500/month).
- **Daily Faceoff:** GREEN.
- **MoneyPuck:** GREEN. (Historical `all_teams.csv` game-by-game verified from 2008-2026. Goalie stats verified via `seasonSummary/{year}/regular/goalies.csv`).

### ACCEPTANCE TEST (PHASE 2)
1. Compare paired expected-goal squared error (MSE) and probability log-loss against simpler baselines (trailing league average, simple home/away rates).
2. Use block bootstrap by week to account for chronological dependence.
3. Require 95% confidence interval to exclude zero (statistical credibility).
4. Require a minimum 2% reduction in out-of-sample RMSE vs baseline (practical significance).
5. Default to the simpler model if evidence is ambiguous.

### UNVALIDATED / EXPERIMENTAL
- The historical team/xG model features are currently UNVALIDATED.

### NEXT STEP
Phase 1 is complete. Update STATE.md to lock in these rules, then paste "Done" to begin Phase 2: Historical Team/xG Model.
