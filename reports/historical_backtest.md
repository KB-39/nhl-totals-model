# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3174
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.864 goals
**Average settled total:** 6.2 | **Average fair_total:** 6.191

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1058 | 5.98 | 5.99 | 52.1 |
| Middle third | 1058 | 6.18 | 6.17 | 55.0 |
| High third | 1058 | 6.42 | 6.43 | 61.2 |

- **High third minus Low third (Over 5.5 hit %):** +9.1 points (95% bootstrap CI [+4.8, +12.9])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1058 | 5.98 | 5.99 | 41.5 |
| Middle third | 1058 | 6.18 | 6.17 | 45.1 |
| High third | 1058 | 6.42 | 6.43 | 49.1 |

- **High third minus Low third (Over 6.5 hit %):** +7.6 points (95% bootstrap CI [+3.0, +11.5])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24472 vs **Base Rate Brier:** 0.24630 (diff: -0.00158)
- **Model Log Loss:** 0.68251 vs **Base Rate Log Loss:** 0.68573 (diff: -0.00323)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 952 | 54.2% | 55.1% | +1.0% |
| 55.5-58.0% | 943 | 56.7% | 55.1% | -1.6% |
| 58.0-60.0% | 471 | 58.9% | 59.9% | +1.0% |
| 60.0%+ | 424 | 62.4% | 62.7% | +0.4% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24640 vs **Base Rate Brier:** 0.24771 (diff: -0.00130)
- **Model Log Loss:** 0.68592 vs **Base Rate Log Loss:** 0.68855 (diff: -0.00264)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 314 | 47.6% | 48.7% | +1.1% |
| 50.0-52.5% | 442 | 51.4% | 50.7% | -0.8% |
| 52.5-55.5% | 1036 | 54.1% | 55.1% | +1.0% |
| 55.5-58.0% | 835 | 56.6% | 55.0% | -1.7% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 413
- **Empirical Transfer Weight (OLS w/ intercept):** **0.213 ± 0.888** (intercept: `-0.115`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3805
- **RMSE (Weight=0.40 / Current):** 2.3785
- **RMSE (OLS Fit w/ Intercept):** 2.3765