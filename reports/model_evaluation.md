# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3243
- **Model Total RMSE:** 2.3126
- **RMSE Improvement:** 0.51%
- **95% Bootstrap CI:** [0.2%, 0.81%]
- **Holdout Correlation:** 0.0888

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3134
- **RMSE Improvement:** 0.47%
- **95% Bootstrap CI:** [0.2%, 0.75%]
- **Holdout Correlation:** 0.0848

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.684, 'home_proj_fxGF': 0.5642, 'away_proj_fxGA': 0.6025, 'home_proj_fxGA': 0.6231, 'away_proj_sp_fxGF': 0.1508, 'home_proj_sp_fxGF': 0.2363, 'away_proj_sp_fxGA': 0.5645, 'home_proj_sp_fxGA': 0.0249, 'away_proj_hdGF': -1.2231, 'home_proj_hdGF': -0.5594, 'away_proj_hdGA': -0.2224, 'home_proj_hdGA': 0.2666, 'intercept': 1.2932}

## Acceptance Result
- **PASSED:** True
