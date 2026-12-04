# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3083
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.86 goals
**Average settled total:** 6.192 | **Average fair_total:** 6.181

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 55.9%
- **Base rate Under 5.5:** 44.1%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1028 | 5.98 | 5.99 | 52.1 |
| Middle third | 1027 | 6.17 | 6.17 | 54.7 |
| High third | 1028 | 6.39 | 6.41 | 60.9 |

- **High third minus Low third (Over 5.5 hit %):** +8.8 points (95% bootstrap CI [+4.7, +13.1])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.0%
- **Base rate Under 6.5:** 55.0%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1028 | 5.98 | 5.99 | 41.7 |
| Middle third | 1027 | 6.17 | 6.17 | 44.7 |
| High third | 1028 | 6.39 | 6.41 | 48.6 |

- **High third minus Low third (Over 6.5 hit %):** +6.9 points (95% bootstrap CI [+2.7, +11.2])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24500 vs **Base Rate Brier:** 0.24650 (diff: -0.00150)
- **Model Log Loss:** 0.68307 vs **Base Rate Log Loss:** 0.68612 (diff: -0.00306)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 951 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 936 | 56.7% | 55.2% | -1.5% |
| 58.0-60.0% | 461 | 58.9% | 59.9% | +1.0% |
| 60.0%+ | 351 | 62.2% | 62.4% | +0.2% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24636 vs **Base Rate Brier:** 0.24752 (diff: -0.00116)
- **Model Log Loss:** 0.68583 vs **Base Rate Log Loss:** 0.68818 (diff: -0.00235)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 248 | 47.7% | 49.6% | +1.9% |
| 50.0-52.5% | 427 | 51.5% | 50.6% | -0.9% |
| 52.5-55.5% | 1027 | 54.1% | 55.1% | +1.0% |
| 55.5-58.0% | 835 | 56.6% | 55.0% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 325
- **Empirical Transfer Weight (OLS w/ intercept):** **0.142 ± 0.994** (intercept: `-0.136`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3444
- **RMSE (Weight=0.40 / Current):** 2.3423
- **RMSE (OLS Fit w/ Intercept):** 2.3395