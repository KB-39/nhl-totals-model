# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3157
- **Model Total RMSE:** 2.3029
- **RMSE Improvement:** 0.55%
- **95% Bootstrap CI:** [0.24%, 0.84%]
- **Holdout Correlation:** 0.0945

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3037
- **RMSE Improvement:** 0.52%
- **95% Bootstrap CI:** [0.25%, 0.77%]
- **Holdout Correlation:** 0.0906

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.7108, 'home_proj_fxGF': 0.5749, 'away_proj_fxGA': 0.6147, 'home_proj_fxGA': 0.6201, 'away_proj_sp_fxGF': 0.1309, 'home_proj_sp_fxGF': 0.2577, 'away_proj_sp_fxGA': 0.5754, 'home_proj_sp_fxGA': 0.018, 'away_proj_hdGF': -1.3007, 'home_proj_hdGF': -0.608, 'away_proj_hdGA': -0.2278, 'home_proj_hdGA': 0.27, 'intercept': 1.2671}

## Acceptance Result
- **PASSED:** True
