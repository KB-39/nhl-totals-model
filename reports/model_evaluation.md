# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3261
- **Model Total RMSE:** 2.3146
- **RMSE Improvement:** 0.5%
- **95% Bootstrap CI:** [0.21%, 0.79%]
- **Holdout Correlation:** 0.0883

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3154
- **RMSE Improvement:** 0.46%
- **95% Bootstrap CI:** [0.19%, 0.73%]
- **Holdout Correlation:** 0.0843

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6717, 'home_proj_fxGF': 0.5332, 'away_proj_fxGA': 0.6289, 'home_proj_fxGA': 0.6394, 'away_proj_sp_fxGF': 0.1833, 'home_proj_sp_fxGF': 0.2192, 'away_proj_sp_fxGA': 0.5159, 'home_proj_sp_fxGA': 0.0226, 'away_proj_hdGF': -1.2031, 'home_proj_hdGF': -0.5132, 'away_proj_hdGA': -0.2578, 'home_proj_hdGA': 0.2803, 'intercept': 1.3038}

## Acceptance Result
- **PASSED:** True
