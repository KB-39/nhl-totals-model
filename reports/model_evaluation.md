# Sportsbook-Settled Walk-Forward Model Evaluation (v3.0 — 12-Feature HD)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3177
- **Model Total RMSE:** 2.3047
- **RMSE Improvement:** 0.56%
- **95% Bootstrap CI:** [0.26%, 0.85%]
- **Holdout Correlation:** 0.0958

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3054
- **RMSE Improvement:** 0.53%
- **95% Bootstrap CI:** [0.26%, 0.77%]
- **Holdout Correlation:** 0.0919

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.7135, 'home_proj_fxGF': 0.5794, 'away_proj_fxGA': 0.6359, 'home_proj_fxGA': 0.6147, 'away_proj_sp_fxGF': 0.1457, 'home_proj_sp_fxGF': 0.2351, 'away_proj_sp_fxGA': 0.5664, 'home_proj_sp_fxGA': 0.0211, 'away_proj_hdGF': -1.3134, 'home_proj_hdGF': -0.6194, 'away_proj_hdGA': -0.2357, 'home_proj_hdGA': 0.2836, 'intercept': 1.245}

## Acceptance Result
- **PASSED:** True
