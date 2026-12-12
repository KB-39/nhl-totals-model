# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3245
- **Model Total RMSE:** 2.3125
- **RMSE Improvement:** 0.52%
- **95% Bootstrap CI:** [0.23%, 0.79%]
- **Holdout Correlation:** 0.091

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3133
- **RMSE Improvement:** 0.48%
- **95% Bootstrap CI:** [0.21%, 0.73%]
- **Holdout Correlation:** 0.0868

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6727, 'home_proj_fxGF': 0.5521, 'away_proj_fxGA': 0.6365, 'home_proj_fxGA': 0.6341, 'away_proj_sp_fxGF': 0.1824, 'home_proj_sp_fxGF': 0.2339, 'away_proj_sp_fxGA': 0.5439, 'home_proj_sp_fxGA': 0.025, 'away_proj_hdGF': -1.2046, 'home_proj_hdGF': -0.5424, 'away_proj_hdGA': -0.2951, 'home_proj_hdGA': 0.2486, 'intercept': 1.2723}

## Acceptance Result
- **PASSED:** True
