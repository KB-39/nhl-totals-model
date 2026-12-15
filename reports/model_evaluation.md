# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3259
- **Model Total RMSE:** 2.3141
- **RMSE Improvement:** 0.51%
- **95% Bootstrap CI:** [0.22%, 0.8%]
- **Holdout Correlation:** 0.0894

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3149
- **RMSE Improvement:** 0.47%
- **95% Bootstrap CI:** [0.2%, 0.74%]
- **Holdout Correlation:** 0.0855

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6758, 'home_proj_fxGF': 0.533, 'away_proj_fxGA': 0.631, 'home_proj_fxGA': 0.6344, 'away_proj_sp_fxGF': 0.1799, 'home_proj_sp_fxGF': 0.2247, 'away_proj_sp_fxGA': 0.5309, 'home_proj_sp_fxGA': 0.0222, 'away_proj_hdGF': -1.2193, 'home_proj_hdGF': -0.5232, 'away_proj_hdGA': -0.2706, 'home_proj_hdGA': 0.2818, 'intercept': 1.3062}

## Acceptance Result
- **PASSED:** True
