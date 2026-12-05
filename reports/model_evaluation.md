# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3214
- **Model Total RMSE:** 2.3103
- **RMSE Improvement:** 0.48%
- **95% Bootstrap CI:** [0.17%, 0.79%]
- **Holdout Correlation:** 0.0852

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3111
- **RMSE Improvement:** 0.44%
- **95% Bootstrap CI:** [0.16%, 0.73%]
- **Holdout Correlation:** 0.081

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6688, 'home_proj_fxGF': 0.5441, 'away_proj_fxGA': 0.6038, 'home_proj_fxGA': 0.6245, 'away_proj_sp_fxGF': 0.1537, 'home_proj_sp_fxGF': 0.2611, 'away_proj_sp_fxGA': 0.5557, 'home_proj_sp_fxGA': 0.0041, 'away_proj_hdGF': -1.2025, 'home_proj_hdGF': -0.5322, 'away_proj_hdGA': -0.2229, 'home_proj_hdGA': 0.2431, 'intercept': 1.347}

## Acceptance Result
- **PASSED:** True
