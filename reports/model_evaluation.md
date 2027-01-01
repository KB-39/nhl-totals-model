# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3173
- **Model Total RMSE:** 2.3062
- **RMSE Improvement:** 0.48%
- **95% Bootstrap CI:** [0.19%, 0.78%]
- **Holdout Correlation:** 0.0869

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.307
- **RMSE Improvement:** 0.44%
- **95% Bootstrap CI:** [0.18%, 0.71%]
- **Holdout Correlation:** 0.083

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6827, 'home_proj_fxGF': 0.5318, 'away_proj_fxGA': 0.6342, 'home_proj_fxGA': 0.6064, 'away_proj_sp_fxGF': 0.1578, 'home_proj_sp_fxGF': 0.2126, 'away_proj_sp_fxGA': 0.5108, 'home_proj_sp_fxGA': 0.0046, 'away_proj_hdGF': -1.1816, 'home_proj_hdGF': -0.446, 'away_proj_hdGA': -0.26, 'home_proj_hdGA': 0.3413, 'intercept': 1.3125}

## Acceptance Result
- **PASSED:** True
