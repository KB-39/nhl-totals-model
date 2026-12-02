# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3176
- **Model Total RMSE:** 2.3063
- **RMSE Improvement:** 0.49%
- **95% Bootstrap CI:** [0.17%, 0.8%]
- **Holdout Correlation:** 0.0857

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3071
- **RMSE Improvement:** 0.45%
- **95% Bootstrap CI:** [0.17%, 0.74%]
- **Holdout Correlation:** 0.0817

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6808, 'home_proj_fxGF': 0.566, 'away_proj_fxGA': 0.591, 'home_proj_fxGA': 0.6094, 'away_proj_sp_fxGF': 0.1466, 'home_proj_sp_fxGF': 0.243, 'away_proj_sp_fxGA': 0.5514, 'home_proj_sp_fxGA': 0.007, 'away_proj_hdGF': -1.2266, 'home_proj_hdGF': -0.5879, 'away_proj_hdGA': -0.1906, 'home_proj_hdGA': 0.2971, 'intercept': 1.3578}

## Acceptance Result
- **PASSED:** True
