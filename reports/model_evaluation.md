# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3237
- **Model Total RMSE:** 2.3119
- **RMSE Improvement:** 0.51%
- **95% Bootstrap CI:** [0.21%, 0.81%]
- **Holdout Correlation:** 0.089

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3127
- **RMSE Improvement:** 0.47%
- **95% Bootstrap CI:** [0.2%, 0.75%]
- **Holdout Correlation:** 0.085

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6845, 'home_proj_fxGF': 0.5558, 'away_proj_fxGA': 0.6137, 'home_proj_fxGA': 0.6285, 'away_proj_sp_fxGF': 0.1537, 'home_proj_sp_fxGF': 0.2384, 'away_proj_sp_fxGA': 0.5534, 'home_proj_sp_fxGA': 0.0132, 'away_proj_hdGF': -1.2234, 'home_proj_hdGF': -0.5453, 'away_proj_hdGA': -0.2255, 'home_proj_hdGA': 0.2619, 'intercept': 1.2899}

## Acceptance Result
- **PASSED:** True
