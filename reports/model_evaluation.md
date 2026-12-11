# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.325
- **Model Total RMSE:** 2.3127
- **RMSE Improvement:** 0.53%
- **95% Bootstrap CI:** [0.23%, 0.81%]
- **Holdout Correlation:** 0.0919

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3136
- **RMSE Improvement:** 0.49%
- **95% Bootstrap CI:** [0.21%, 0.74%]
- **Holdout Correlation:** 0.0878

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6815, 'home_proj_fxGF': 0.5517, 'away_proj_fxGA': 0.6372, 'home_proj_fxGA': 0.6356, 'away_proj_sp_fxGF': 0.1753, 'home_proj_sp_fxGF': 0.24, 'away_proj_sp_fxGA': 0.5453, 'home_proj_sp_fxGA': 0.0197, 'away_proj_hdGF': -1.2235, 'home_proj_hdGF': -0.5385, 'away_proj_hdGA': -0.2859, 'home_proj_hdGA': 0.2455, 'intercept': 1.2606}

## Acceptance Result
- **PASSED:** True
