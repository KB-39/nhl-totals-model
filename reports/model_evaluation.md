# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3214
- **Model Total RMSE:** 2.3105
- **RMSE Improvement:** 0.47%
- **95% Bootstrap CI:** [0.18%, 0.77%]
- **Holdout Correlation:** 0.0856

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3113
- **RMSE Improvement:** 0.44%
- **95% Bootstrap CI:** [0.16%, 0.71%]
- **Holdout Correlation:** 0.0817

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6525, 'home_proj_fxGF': 0.5356, 'away_proj_fxGA': 0.626, 'home_proj_fxGA': 0.6209, 'away_proj_sp_fxGF': 0.1627, 'home_proj_sp_fxGF': 0.2086, 'away_proj_sp_fxGA': 0.5143, 'home_proj_sp_fxGA': 0.013, 'away_proj_hdGF': -1.1614, 'home_proj_hdGF': -0.4701, 'away_proj_hdGA': -0.2664, 'home_proj_hdGA': 0.328, 'intercept': 1.3523}

## Acceptance Result
- **PASSED:** True
