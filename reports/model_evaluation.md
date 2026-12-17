# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3249
- **Model Total RMSE:** 2.3133
- **RMSE Improvement:** 0.5%
- **95% Bootstrap CI:** [0.21%, 0.79%]
- **Holdout Correlation:** 0.0887

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3141
- **RMSE Improvement:** 0.47%
- **95% Bootstrap CI:** [0.19%, 0.73%]
- **Holdout Correlation:** 0.0848

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6751, 'home_proj_fxGF': 0.5356, 'away_proj_fxGA': 0.6284, 'home_proj_fxGA': 0.6363, 'away_proj_sp_fxGF': 0.1809, 'home_proj_sp_fxGF': 0.2194, 'away_proj_sp_fxGA': 0.5172, 'home_proj_sp_fxGA': 0.0239, 'away_proj_hdGF': -1.2074, 'home_proj_hdGF': -0.5188, 'away_proj_hdGA': -0.256, 'home_proj_hdGA': 0.2839, 'intercept': 1.3013}

## Acceptance Result
- **PASSED:** True
