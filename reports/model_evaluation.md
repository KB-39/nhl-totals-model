# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.323
- **Model Total RMSE:** 2.3116
- **RMSE Improvement:** 0.49%
- **95% Bootstrap CI:** [0.2%, 0.79%]
- **Holdout Correlation:** 0.0871

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3124
- **RMSE Improvement:** 0.45%
- **95% Bootstrap CI:** [0.18%, 0.73%]
- **Holdout Correlation:** 0.0833

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.659, 'home_proj_fxGF': 0.5242, 'away_proj_fxGA': 0.6335, 'home_proj_fxGA': 0.6361, 'away_proj_sp_fxGF': 0.1805, 'home_proj_sp_fxGF': 0.213, 'away_proj_sp_fxGA': 0.5155, 'home_proj_sp_fxGA': 0.0212, 'away_proj_hdGF': -1.1805, 'home_proj_hdGF': -0.4954, 'away_proj_hdGA': -0.2602, 'home_proj_hdGA': 0.3038, 'intercept': 1.3209}

## Acceptance Result
- **PASSED:** True
