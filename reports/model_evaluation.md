# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3185
- **Model Total RMSE:** 2.3079
- **RMSE Improvement:** 0.46%
- **95% Bootstrap CI:** [0.16%, 0.75%]
- **Holdout Correlation:** 0.0841

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3086
- **RMSE Improvement:** 0.43%
- **95% Bootstrap CI:** [0.15%, 0.69%]
- **Holdout Correlation:** 0.0803

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6561, 'home_proj_fxGF': 0.5297, 'away_proj_fxGA': 0.6191, 'home_proj_fxGA': 0.6149, 'away_proj_sp_fxGF': 0.1586, 'home_proj_sp_fxGF': 0.2102, 'away_proj_sp_fxGA': 0.5142, 'home_proj_sp_fxGA': -0.0006, 'away_proj_hdGF': -1.1655, 'home_proj_hdGF': -0.4487, 'away_proj_hdGA': -0.2359, 'home_proj_hdGA': 0.3364, 'intercept': 1.3675}

## Acceptance Result
- **PASSED:** True
