# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3051
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.858 goals
**Average settled total:** 6.193 | **Average fair_total:** 6.178

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.0%
- **Base rate Under 5.5:** 44.0%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1017 | 5.98 | 5.99 | 52.2 |
| Middle third | 1017 | 6.17 | 6.16 | 54.5 |
| High third | 1017 | 6.39 | 6.43 | 61.3 |

- **High third minus Low third (Over 5.5 hit %):** +9.0 points (95% bootstrap CI [+4.9, +13.4])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.1%
- **Base rate Under 6.5:** 54.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1017 | 5.98 | 5.99 | 41.9 |
| Middle third | 1017 | 6.17 | 6.16 | 44.1 |
| High third | 1017 | 6.39 | 6.43 | 49.3 |

- **High third minus Low third (Over 6.5 hit %):** +7.4 points (95% bootstrap CI [+3.2, +12.0])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24473 vs **Base Rate Brier:** 0.24642 (diff: -0.00169)
- **Model Log Loss:** 0.68251 vs **Base Rate Log Loss:** 0.68597 (diff: -0.00347)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 949 | 54.2% | 55.1% | +0.9% |
| 55.5-58.0% | 933 | 56.7% | 55.2% | -1.5% |
| 58.0-60.0% | 457 | 58.9% | 60.0% | +1.0% |
| 60.0%+ | 328 | 62.2% | 63.7% | +1.5% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24625 vs **Base Rate Brier:** 0.24760 (diff: -0.00134)
- **Model Log Loss:** 0.68562 vs **Base Rate Log Loss:** 0.68834 (diff: -0.00272)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 230 | 47.8% | 47.8% | +0.1% |
| 50.0-52.5% | 417 | 51.5% | 50.8% | -0.6% |
| 52.5-55.5% | 1024 | 54.1% | 55.1% | +0.9% |
| 55.5-58.0% | 834 | 56.6% | 54.9% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 293
- **Empirical Transfer Weight (OLS w/ intercept):** **0.023 ± 1.032** (intercept: `-0.112`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3261
- **RMSE (Weight=0.40 / Current):** 2.3250
- **RMSE (OLS Fit w/ Intercept):** 2.3233