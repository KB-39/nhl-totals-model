# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3153
- **Model Total RMSE:** 2.3024
- **RMSE Improvement:** 0.56%
- **95% Bootstrap CI:** [0.25%, 0.84%]
- **Holdout Correlation:** 0.0953

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3031
- **RMSE Improvement:** 0.53%
- **95% Bootstrap CI:** [0.26%, 0.77%]
- **Holdout Correlation:** 0.0916

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.7048, 'home_proj_fxGF': 0.5834, 'away_proj_fxGA': 0.6243, 'home_proj_fxGA': 0.6099, 'away_proj_sp_fxGF': 0.1448, 'home_proj_sp_fxGF': 0.2404, 'away_proj_sp_fxGA': 0.5652, 'home_proj_sp_fxGA': 0.0346, 'away_proj_hdGF': -1.3142, 'home_proj_hdGF': -0.6273, 'away_proj_hdGA': -0.2238, 'home_proj_hdGA': 0.2977, 'intercept': 1.2613}

## Acceptance Result
- **PASSED:** True
