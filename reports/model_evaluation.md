# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3195
- **Model Total RMSE:** 2.3085
- **RMSE Improvement:** 0.47%
- **95% Bootstrap CI:** [0.17%, 0.79%]
- **Holdout Correlation:** 0.0844

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3093
- **RMSE Improvement:** 0.44%
- **95% Bootstrap CI:** [0.15%, 0.73%]
- **Holdout Correlation:** 0.0802

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6685, 'home_proj_fxGF': 0.5536, 'away_proj_fxGA': 0.6019, 'home_proj_fxGA': 0.6123, 'away_proj_sp_fxGF': 0.1547, 'home_proj_sp_fxGF': 0.2473, 'away_proj_sp_fxGA': 0.5568, 'home_proj_sp_fxGA': 0.0026, 'away_proj_hdGF': -1.2071, 'home_proj_hdGF': -0.5381, 'away_proj_hdGA': -0.2171, 'home_proj_hdGA': 0.2624, 'intercept': 1.3612}

## Acceptance Result
- **PASSED:** True
