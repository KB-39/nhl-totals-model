# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3202
- **Model Total RMSE:** 2.3096
- **RMSE Improvement:** 0.46%
- **95% Bootstrap CI:** [0.16%, 0.75%]
- **Holdout Correlation:** 0.0842

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3103
- **RMSE Improvement:** 0.43%
- **95% Bootstrap CI:** [0.15%, 0.71%]
- **Holdout Correlation:** 0.0804

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6545, 'home_proj_fxGF': 0.5255, 'away_proj_fxGA': 0.6245, 'home_proj_fxGA': 0.6176, 'away_proj_sp_fxGF': 0.161, 'home_proj_sp_fxGF': 0.2121, 'away_proj_sp_fxGA': 0.5121, 'home_proj_sp_fxGA': 0.0028, 'away_proj_hdGF': -1.1636, 'home_proj_hdGF': -0.4495, 'away_proj_hdGA': -0.2487, 'home_proj_hdGA': 0.3348, 'intercept': 1.3646}

## Acceptance Result
- **PASSED:** True
