# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3178
- **Model Total RMSE:** 2.3068
- **RMSE Improvement:** 0.47%
- **95% Bootstrap CI:** [0.19%, 0.77%]
- **Holdout Correlation:** 0.0863

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3076
- **RMSE Improvement:** 0.44%
- **95% Bootstrap CI:** [0.17%, 0.71%]
- **Holdout Correlation:** 0.0824

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6719, 'home_proj_fxGF': 0.5352, 'away_proj_fxGA': 0.6275, 'home_proj_fxGA': 0.6134, 'away_proj_sp_fxGF': 0.1619, 'home_proj_sp_fxGF': 0.2138, 'away_proj_sp_fxGA': 0.5062, 'home_proj_sp_fxGA': 0.0125, 'away_proj_hdGF': -1.1845, 'home_proj_hdGF': -0.4535, 'away_proj_hdGA': -0.2468, 'home_proj_hdGA': 0.3219, 'intercept': 1.3271}

## Acceptance Result
- **PASSED:** True
