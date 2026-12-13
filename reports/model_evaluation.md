# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3275
- **Model Total RMSE:** 2.3156
- **RMSE Improvement:** 0.51%
- **95% Bootstrap CI:** [0.22%, 0.78%]
- **Holdout Correlation:** 0.0899

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3164
- **RMSE Improvement:** 0.48%
- **95% Bootstrap CI:** [0.21%, 0.73%]
- **Holdout Correlation:** 0.086

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6751, 'home_proj_fxGF': 0.5394, 'away_proj_fxGA': 0.6313, 'home_proj_fxGA': 0.6361, 'away_proj_sp_fxGF': 0.1782, 'home_proj_sp_fxGF': 0.2299, 'away_proj_sp_fxGA': 0.5322, 'home_proj_sp_fxGA': 0.0245, 'away_proj_hdGF': -1.2162, 'home_proj_hdGF': -0.5294, 'away_proj_hdGA': -0.2709, 'home_proj_hdGA': 0.2735, 'intercept': 1.2906}

## Acceptance Result
- **PASSED:** True
