# Sportsbook-Settled Walk-Forward Model Evaluation
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: Unscaled Ridge (alpha=1.0) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3177
- **Model Total RMSE:** 2.308
- **RMSE Improvement:** 0.42%
- **95% Bootstrap CI:** [0.17%, 0.65%]
- **Holdout Correlation:** 0.0784

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=1467.8)
- **Candidate Total RMSE:** 2.3098
- **RMSE Improvement:** 0.34%
- **95% Bootstrap CI:** [0.13%, 0.54%]
- **Holdout Correlation:** 0.0705

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.2867, 'home_proj_fxGF': 0.3996, 'away_proj_fxGA': 0.5622, 'home_proj_fxGA': 0.7425, 'away_proj_sp_fxGF': 0.1768, 'home_proj_sp_fxGF': 0.2518, 'away_proj_sp_fxGA': 0.4978, 'home_proj_sp_fxGA': -0.0875, 'intercept': 1.4581}

## Acceptance Result
- **PASSED:** True
