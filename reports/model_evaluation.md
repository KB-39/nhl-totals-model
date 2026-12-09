# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3245
- **Model Total RMSE:** 2.312
- **RMSE Improvement:** 0.54%
- **95% Bootstrap CI:** [0.24%, 0.82%]
- **Holdout Correlation:** 0.0929

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3128
- **RMSE Improvement:** 0.5%
- **95% Bootstrap CI:** [0.22%, 0.76%]
- **Holdout Correlation:** 0.089

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6893, 'home_proj_fxGF': 0.5534, 'away_proj_fxGA': 0.6399, 'home_proj_fxGA': 0.6273, 'away_proj_sp_fxGF': 0.1636, 'home_proj_sp_fxGF': 0.25, 'away_proj_sp_fxGA': 0.5463, 'home_proj_sp_fxGA': 0.0301, 'away_proj_hdGF': -1.2457, 'home_proj_hdGF': -0.5575, 'away_proj_hdGA': -0.2778, 'home_proj_hdGA': 0.2611, 'intercept': 1.2534}

## Acceptance Result
- **PASSED:** True
