# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3175
- **Model Total RMSE:** 2.3045
- **RMSE Improvement:** 0.56%
- **95% Bootstrap CI:** [0.26%, 0.85%]
- **Holdout Correlation:** 0.0959

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3052
- **RMSE Improvement:** 0.53%
- **95% Bootstrap CI:** [0.26%, 0.77%]
- **Holdout Correlation:** 0.0921

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.7167, 'home_proj_fxGF': 0.5757, 'away_proj_fxGA': 0.6367, 'home_proj_fxGA': 0.6131, 'away_proj_sp_fxGF': 0.148, 'home_proj_sp_fxGF': 0.2381, 'away_proj_sp_fxGA': 0.5653, 'home_proj_sp_fxGA': 0.02, 'away_proj_hdGF': -1.3231, 'home_proj_hdGF': -0.618, 'away_proj_hdGA': -0.2354, 'home_proj_hdGA': 0.2847, 'intercept': 1.2487}

## Acceptance Result
- **PASSED:** True
