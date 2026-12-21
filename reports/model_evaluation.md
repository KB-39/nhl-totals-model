# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3203
- **Model Total RMSE:** 2.309
- **RMSE Improvement:** 0.49%
- **95% Bootstrap CI:** [0.2%, 0.78%]
- **Holdout Correlation:** 0.0871

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3098
- **RMSE Improvement:** 0.45%
- **95% Bootstrap CI:** [0.18%, 0.73%]
- **Holdout Correlation:** 0.0832

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6548, 'home_proj_fxGF': 0.5352, 'away_proj_fxGA': 0.6268, 'home_proj_fxGA': 0.6368, 'away_proj_sp_fxGF': 0.1765, 'home_proj_sp_fxGF': 0.2045, 'away_proj_sp_fxGA': 0.5175, 'home_proj_sp_fxGA': 0.0169, 'away_proj_hdGF': -1.1737, 'home_proj_hdGF': -0.4899, 'away_proj_hdGA': -0.2647, 'home_proj_hdGA': 0.3085, 'intercept': 1.3265}

## Acceptance Result
- **PASSED:** True
