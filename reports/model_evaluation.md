# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3184
- **Model Total RMSE:** 2.3064
- **RMSE Improvement:** 0.52%
- **95% Bootstrap CI:** [0.18%, 0.82%]
- **Holdout Correlation:** 0.0898

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3071
- **RMSE Improvement:** 0.48%
- **95% Bootstrap CI:** [0.17%, 0.75%]
- **Holdout Correlation:** 0.0859

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6926, 'home_proj_fxGF': 0.5705, 'away_proj_fxGA': 0.6021, 'home_proj_fxGA': 0.6119, 'away_proj_sp_fxGF': 0.1412, 'home_proj_sp_fxGF': 0.2472, 'away_proj_sp_fxGA': 0.5724, 'home_proj_sp_fxGA': 0.014, 'away_proj_hdGF': -1.2573, 'home_proj_hdGF': -0.6022, 'away_proj_hdGA': -0.2072, 'home_proj_hdGA': 0.2797, 'intercept': 1.3157}

## Acceptance Result
- **PASSED:** True
