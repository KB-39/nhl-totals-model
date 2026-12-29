# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3249
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.857 goals
**Average settled total:** 6.199 | **Average fair_total:** 6.2

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1083 | 5.99 | 5.98 | 51.8 |
| Middle third | 1083 | 6.18 | 6.19 | 55.6 |
| High third | 1083 | 6.43 | 6.43 | 60.9 |

- **High third minus Low third (Over 5.5 hit %):** +9.1 points (95% bootstrap CI [+4.9, +13.4])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1083 | 5.99 | 5.98 | 41.2 |
| Middle third | 1083 | 6.18 | 6.19 | 45.4 |
| High third | 1083 | 6.43 | 6.43 | 49.0 |

- **High third minus Low third (Over 6.5 hit %):** +7.8 points (95% bootstrap CI [+3.8, +12.0])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24478 vs **Base Rate Brier:** 0.24627 (diff: -0.00149)
- **Model Log Loss:** 0.68264 vs **Base Rate Log Loss:** 0.68566 (diff: -0.00303)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 953 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 945 | 56.7% | 55.0% | -1.7% |
| 58.0-60.0% | 481 | 58.9% | 59.9% | +0.9% |
| 60.0%+ | 486 | 62.5% | 62.1% | -0.3% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24644 vs **Base Rate Brier:** 0.24771 (diff: -0.00127)
- **Model Log Loss:** 0.68598 vs **Base Rate Log Loss:** 0.68856 (diff: -0.00258)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 366 | 47.6% | 48.4% | +0.8% |
| 50.0-52.5% | 462 | 51.4% | 51.5% | +0.1% |
| 52.5-55.5% | 1038 | 54.1% | 55.2% | +1.1% |
| 55.5-58.0% | 836 | 56.6% | 55.0% | -1.6% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 487
- **Empirical Transfer Weight (OLS w/ intercept):** **0.461 ± 0.800** (intercept: `-0.130`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3372
- **RMSE (Weight=0.40 / Current):** 2.3337
- **RMSE (OLS Fit w/ Intercept):** 2.3297