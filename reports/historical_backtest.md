# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3059
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.858 goals
**Average settled total:** 6.191 | **Average fair_total:** 6.179

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 55.9%
- **Base rate Under 5.5:** 44.1%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1020 | 5.98 | 5.99 | 52.2 |
| Middle third | 1019 | 6.17 | 6.17 | 54.7 |
| High third | 1020 | 6.39 | 6.41 | 60.9 |

- **High third minus Low third (Over 5.5 hit %):** +8.7 points (95% bootstrap CI [+4.5, +12.7])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.0%
- **Base rate Under 6.5:** 55.0%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1020 | 5.98 | 5.99 | 41.9 |
| Middle third | 1019 | 6.17 | 6.17 | 44.4 |
| High third | 1020 | 6.39 | 6.41 | 48.9 |

- **High third minus Low third (Over 6.5 hit %):** +7.1 points (95% bootstrap CI [+2.6, +11.2])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24493 vs **Base Rate Brier:** 0.24652 (diff: -0.00159)
- **Model Log Loss:** 0.68292 vs **Base Rate Log Loss:** 0.68617 (diff: -0.00325)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 949 | 54.2% | 55.1% | +0.9% |
| 55.5-58.0% | 933 | 56.7% | 55.2% | -1.5% |
| 58.0-60.0% | 459 | 58.9% | 59.7% | +0.8% |
| 60.0%+ | 334 | 62.2% | 63.2% | +1.0% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24627 vs **Base Rate Brier:** 0.24755 (diff: -0.00128)
- **Model Log Loss:** 0.68565 vs **Base Rate Log Loss:** 0.68823 (diff: -0.00258)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 235 | 47.8% | 48.5% | +0.8% |
| 50.0-52.5% | 420 | 51.5% | 51.0% | -0.5% |
| 52.5-55.5% | 1024 | 54.1% | 55.1% | +0.9% |
| 55.5-58.0% | 834 | 56.6% | 54.9% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 301
- **Empirical Transfer Weight (OLS w/ intercept):** **0.107 ± 1.027** (intercept: `-0.139`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3278
- **RMSE (Weight=0.40 / Current):** 2.3259
- **RMSE (OLS Fit w/ Intercept):** 2.3230