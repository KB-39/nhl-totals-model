# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3217
- **Model Total RMSE:** 2.3105
- **RMSE Improvement:** 0.49%
- **95% Bootstrap CI:** [0.19%, 0.79%]
- **Holdout Correlation:** 0.0873

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3112
- **RMSE Improvement:** 0.45%
- **95% Bootstrap CI:** [0.18%, 0.72%]
- **Holdout Correlation:** 0.0835

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6519, 'home_proj_fxGF': 0.5299, 'away_proj_fxGA': 0.6319, 'home_proj_fxGA': 0.6294, 'away_proj_sp_fxGF': 0.1683, 'home_proj_sp_fxGF': 0.2152, 'away_proj_sp_fxGA': 0.5186, 'home_proj_sp_fxGA': 0.011, 'away_proj_hdGF': -1.1784, 'home_proj_hdGF': -0.4844, 'away_proj_hdGA': -0.2807, 'home_proj_hdGA': 0.3255, 'intercept': 1.3491}

## Acceptance Result
- **PASSED:** True
