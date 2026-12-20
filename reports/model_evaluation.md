# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3223
- **Model Total RMSE:** 2.3111
- **RMSE Improvement:** 0.48%
- **95% Bootstrap CI:** [0.19%, 0.78%]
- **Holdout Correlation:** 0.0866

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3119
- **RMSE Improvement:** 0.45%
- **95% Bootstrap CI:** [0.17%, 0.73%]
- **Holdout Correlation:** 0.0827

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6561, 'home_proj_fxGF': 0.5324, 'away_proj_fxGA': 0.6303, 'home_proj_fxGA': 0.6358, 'away_proj_sp_fxGF': 0.1801, 'home_proj_sp_fxGF': 0.2046, 'away_proj_sp_fxGA': 0.5109, 'home_proj_sp_fxGA': 0.0151, 'away_proj_hdGF': -1.1733, 'home_proj_hdGF': -0.4886, 'away_proj_hdGA': -0.2648, 'home_proj_hdGA': 0.3086, 'intercept': 1.3283}

## Acceptance Result
- **PASSED:** True
