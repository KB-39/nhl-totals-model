# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3166
- **Model Total RMSE:** 2.3059
- **RMSE Improvement:** 0.46%
- **95% Bootstrap CI:** [0.18%, 0.75%]
- **Holdout Correlation:** 0.0851

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3066
- **RMSE Improvement:** 0.43%
- **95% Bootstrap CI:** [0.16%, 0.7%]
- **Holdout Correlation:** 0.0813

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6708, 'home_proj_fxGF': 0.5358, 'away_proj_fxGA': 0.623, 'home_proj_fxGA': 0.6072, 'away_proj_sp_fxGF': 0.1616, 'home_proj_sp_fxGF': 0.2158, 'away_proj_sp_fxGA': 0.5028, 'home_proj_sp_fxGA': 0.0097, 'away_proj_hdGF': -1.1758, 'home_proj_hdGF': -0.4534, 'away_proj_hdGA': -0.2336, 'home_proj_hdGA': 0.3341, 'intercept': 1.3348}

## Acceptance Result
- **PASSED:** True
