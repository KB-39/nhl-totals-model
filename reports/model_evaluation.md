# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3178
- **Model Total RMSE:** 2.3058
- **RMSE Improvement:** 0.52%
- **95% Bootstrap CI:** [0.18%, 0.82%]
- **Holdout Correlation:** 0.0897

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3065
- **RMSE Improvement:** 0.48%
- **95% Bootstrap CI:** [0.17%, 0.75%]
- **Holdout Correlation:** 0.0858

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6931, 'home_proj_fxGF': 0.5706, 'away_proj_fxGA': 0.6024, 'home_proj_fxGA': 0.6101, 'away_proj_sp_fxGF': 0.1378, 'home_proj_sp_fxGF': 0.2463, 'away_proj_sp_fxGA': 0.5734, 'home_proj_sp_fxGA': 0.014, 'away_proj_hdGF': -1.2563, 'home_proj_hdGF': -0.5983, 'away_proj_hdGA': -0.2052, 'home_proj_hdGA': 0.2803, 'intercept': 1.3165}

## Acceptance Result
- **PASSED:** True
