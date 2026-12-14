# Sportsbook-Settled Walk-Forward Model Evaluation (v4.0 — 12-Feature HD Core)
- **Status:** GREEN
- **Evaluation Protocol:** Expanding walk-forward (2021..(s-1) -> s for s in 2024, 2025, 2026)

## Champion: 12-Feature Ridge (alpha=10.0, HD hl=25) vs Trailing Season Baseline
- **Baseline Total RMSE:** 2.3274
- **Model Total RMSE:** 2.3156
- **RMSE Improvement:** 0.51%
- **95% Bootstrap CI:** [0.22%, 0.78%]
- **Holdout Correlation:** 0.0894

## Diagnostic Candidate: StandardScaler + TimeSeriesSplit RidgeCV (alpha=562.34)
- **Candidate Total RMSE:** 2.3164
- **RMSE Improvement:** 0.47%
- **95% Bootstrap CI:** [0.2%, 0.73%]
- **Holdout Correlation:** 0.0856

## Live Production Parameters (2021+ Fit)
- **Coefficients:** {'away_proj_fxGF': 0.6754, 'home_proj_fxGF': 0.5372, 'away_proj_fxGA': 0.6296, 'home_proj_fxGA': 0.6331, 'away_proj_sp_fxGF': 0.1812, 'home_proj_sp_fxGF': 0.2254, 'away_proj_sp_fxGA': 0.531, 'home_proj_sp_fxGA': 0.0234, 'away_proj_hdGF': -1.2195, 'home_proj_hdGF': -0.5307, 'away_proj_hdGA': -0.2742, 'home_proj_hdGA': 0.2863, 'intercept': 1.3048}

## Acceptance Result
- **PASSED:** True
