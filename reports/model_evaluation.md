# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3215
- **Model Total RMSE:** 2.3103
- **RMSE Improvement:** 0.49%
- **95% Bootstrap CI:** [0.19%, 0.79%]
- **Holdout Correlation:** 0.087

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3111
- **RMSE Improvement:** 0.45%
- **95% Bootstrap CI:** [0.17%, 0.72%]
- **Holdout Correlation:** 0.0831

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6492, 'home_proj_fxGF': 0.531, 'away_proj_fxGA': 0.6359, 'home_proj_fxGA': 0.6369, 'away_proj_sp_fxGF': 0.1774, 'home_proj_sp_fxGF': 0.2118, 'away_proj_sp_fxGA': 0.5077, 'home_proj_sp_fxGA': 0.0131, 'away_proj_hdGF': -1.1705, 'home_proj_hdGF': -0.4807, 'away_proj_hdGA': -0.2681, 'home_proj_hdGA': 0.312, 'intercept': 1.3265}

## Acceptance Result
- **PASSED:** True
