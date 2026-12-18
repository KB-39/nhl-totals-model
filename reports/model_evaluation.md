# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3251
- **Model Total RMSE:** 2.3138
- **RMSE Improvement:** 0.49%
- **95% Bootstrap CI:** [0.19%, 0.78%]
- **Holdout Correlation:** 0.0868

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3145
- **RMSE Improvement:** 0.45%
- **95% Bootstrap CI:** [0.18%, 0.73%]
- **Holdout Correlation:** 0.0829

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.661, 'home_proj_fxGF': 0.5229, 'away_proj_fxGA': 0.632, 'home_proj_fxGA': 0.6339, 'away_proj_sp_fxGF': 0.1791, 'home_proj_sp_fxGF': 0.2174, 'away_proj_sp_fxGA': 0.5166, 'home_proj_sp_fxGA': 0.019, 'away_proj_hdGF': -1.1813, 'home_proj_hdGF': -0.5011, 'away_proj_hdGA': -0.2528, 'home_proj_hdGA': 0.3051, 'intercept': 1.3237}

## Acceptance Result
- **PASSED:** True
