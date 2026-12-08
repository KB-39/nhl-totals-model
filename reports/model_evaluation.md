# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3246
- **Model Total RMSE:** 2.3129
- **RMSE Improvement:** 0.5%
- **95% Bootstrap CI:** [0.21%, 0.78%]
- **Holdout Correlation:** 0.0886

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3137
- **RMSE Improvement:** 0.47%
- **95% Bootstrap CI:** [0.2%, 0.73%]
- **Holdout Correlation:** 0.0845

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6834, 'home_proj_fxGF': 0.5463, 'away_proj_fxGA': 0.6197, 'home_proj_fxGA': 0.6276, 'away_proj_sp_fxGF': 0.1587, 'home_proj_sp_fxGF': 0.2488, 'away_proj_sp_fxGA': 0.5478, 'home_proj_sp_fxGA': 0.0101, 'away_proj_hdGF': -1.2276, 'home_proj_hdGF': -0.5284, 'away_proj_hdGA': -0.2367, 'home_proj_hdGA': 0.2581, 'intercept': 1.2951}

## Acceptance Result
- **PASSED:** True
