# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3189
- **Model Total RMSE:** 2.3077
- **RMSE Improvement:** 0.48%
- **95% Bootstrap CI:** [0.17%, 0.8%]
- **Holdout Correlation:** 0.0854

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3084
- **RMSE Improvement:** 0.45%
- **95% Bootstrap CI:** [0.17%, 0.74%]
- **Holdout Correlation:** 0.0814

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6747, 'home_proj_fxGF': 0.5669, 'away_proj_fxGA': 0.5945, 'home_proj_fxGA': 0.6098, 'away_proj_sp_fxGF': 0.1544, 'home_proj_sp_fxGF': 0.241, 'away_proj_sp_fxGA': 0.545, 'home_proj_sp_fxGA': 0.0059, 'away_proj_hdGF': -1.2278, 'home_proj_hdGF': -0.5819, 'away_proj_hdGA': -0.1857, 'home_proj_hdGA': 0.2853, 'intercept': 1.3629}

## Acceptance Result
- **PASSED:** True
