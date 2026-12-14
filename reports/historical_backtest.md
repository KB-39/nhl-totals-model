# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3154
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.866 goals
**Average settled total:** 6.199 | **Average fair_total:** 6.189

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1052 | 5.98 | 5.99 | 52.1 |
| Middle third | 1051 | 6.17 | 6.17 | 55.0 |
| High third | 1051 | 6.41 | 6.43 | 61.1 |

- **High third minus Low third (Over 5.5 hit %):** +9.0 points (95% bootstrap CI [+5.0, +13.2])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1052 | 5.98 | 5.99 | 41.6 |
| Middle third | 1051 | 6.17 | 6.17 | 44.9 |
| High third | 1051 | 6.41 | 6.43 | 49.0 |

- **High third minus Low third (Over 6.5 hit %):** +7.4 points (95% bootstrap CI [+3.3, +11.6])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24476 vs **Base Rate Brier:** 0.24633 (diff: -0.00157)
- **Model Log Loss:** 0.68260 vs **Base Rate Log Loss:** 0.68579 (diff: -0.00320)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 952 | 54.2% | 55.1% | +1.0% |
| 55.5-58.0% | 941 | 56.7% | 55.2% | -1.5% |
| 58.0-60.0% | 471 | 58.9% | 59.9% | +1.0% |
| 60.0%+ | 406 | 62.4% | 62.8% | +0.4% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24639 vs **Base Rate Brier:** 0.24768 (diff: -0.00129)
- **Model Log Loss:** 0.68589 vs **Base Rate Log Loss:** 0.68849 (diff: -0.00261)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 299 | 47.6% | 48.8% | +1.2% |
| 50.0-52.5% | 439 | 51.5% | 50.6% | -0.9% |
| 52.5-55.5% | 1034 | 54.1% | 55.1% | +1.0% |
| 55.5-58.0% | 835 | 56.6% | 55.0% | -1.7% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 394
- **Empirical Transfer Weight (OLS w/ intercept):** **-0.017 ± 0.920** (intercept: `-0.128`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3989
- **RMSE (Weight=0.40 / Current):** 2.3977
- **RMSE (OLS Fit w/ Intercept):** 2.3955