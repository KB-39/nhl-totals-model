# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3150
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.865 goals
**Average settled total:** 6.2 | **Average fair_total:** 6.189

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1050 | 5.98 | 6.00 | 52.2 |
| Middle third | 1050 | 6.17 | 6.17 | 55.0 |
| High third | 1050 | 6.41 | 6.43 | 61.0 |

- **High third minus Low third (Over 5.5 hit %):** +8.9 points (95% bootstrap CI [+4.8, +13.0])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1050 | 5.98 | 6.00 | 41.7 |
| Middle third | 1050 | 6.17 | 6.17 | 44.9 |
| High third | 1050 | 6.41 | 6.43 | 49.0 |

- **High third minus Low third (Over 6.5 hit %):** +7.2 points (95% bootstrap CI [+3.1, +11.6])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24473 vs **Base Rate Brier:** 0.24632 (diff: -0.00160)
- **Model Log Loss:** 0.68252 vs **Base Rate Log Loss:** 0.68578 (diff: -0.00326)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 952 | 54.2% | 55.1% | +1.0% |
| 55.5-58.0% | 941 | 56.7% | 55.2% | -1.5% |
| 58.0-60.0% | 470 | 58.9% | 60.0% | +1.1% |
| 60.0%+ | 403 | 62.4% | 62.8% | +0.4% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24637 vs **Base Rate Brier:** 0.24767 (diff: -0.00130)
- **Model Log Loss:** 0.68585 vs **Base Rate Log Loss:** 0.68848 (diff: -0.00263)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 296 | 47.6% | 49.0% | +1.3% |
| 50.0-52.5% | 438 | 51.5% | 50.5% | -1.0% |
| 52.5-55.5% | 1034 | 54.1% | 55.1% | +1.0% |
| 55.5-58.0% | 835 | 56.6% | 55.0% | -1.7% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 390
- **Empirical Transfer Weight (OLS w/ intercept):** **-0.121 ± 0.925** (intercept: `-0.134`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3998
- **RMSE (Weight=0.40 / Current):** 2.3990
- **RMSE (OLS Fit w/ Intercept):** 2.3966