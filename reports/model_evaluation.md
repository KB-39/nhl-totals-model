# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3181
- **Model Total RMSE:** 2.3066
- **RMSE Improvement:** 0.5%
- **95% Bootstrap CI:** [0.19%, 0.81%]
- **Holdout Correlation:** 0.0868

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3074
- **RMSE Improvement:** 0.46%
- **95% Bootstrap CI:** [0.17%, 0.74%]
- **Holdout Correlation:** 0.0828

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6849, 'home_proj_fxGF': 0.5634, 'away_proj_fxGA': 0.6061, 'home_proj_fxGA': 0.6036, 'away_proj_sp_fxGF': 0.1309, 'home_proj_sp_fxGF': 0.2432, 'away_proj_sp_fxGA': 0.5593, 'home_proj_sp_fxGA': 0.0096, 'away_proj_hdGF': -1.2282, 'home_proj_hdGF': -0.5852, 'away_proj_hdGA': -0.2065, 'home_proj_hdGA': 0.3109, 'intercept': 1.3415}

## Acceptance Result
- **PASSED:** True
