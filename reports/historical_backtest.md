# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3105
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.862 goals
**Average settled total:** 6.195 | **Average fair_total:** 6.184

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 55.9%
- **Base rate Under 5.5:** 44.1%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1035 | 5.98 | 5.99 | 52.2 |
| Middle third | 1035 | 6.17 | 6.19 | 55.0 |
| High third | 1035 | 6.40 | 6.41 | 60.7 |

- **High third minus Low third (Over 5.5 hit %):** +8.5 points (95% bootstrap CI [+4.4, +13.3])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.1%
- **Base rate Under 6.5:** 54.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1035 | 5.98 | 5.99 | 41.7 |
| Middle third | 1035 | 6.17 | 6.19 | 44.9 |
| High third | 1035 | 6.40 | 6.41 | 48.5 |

- **High third minus Low third (Over 6.5 hit %):** +6.8 points (95% bootstrap CI [+2.3, +11.3])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24494 vs **Base Rate Brier:** 0.24647 (diff: -0.00153)
- **Model Log Loss:** 0.68294 vs **Base Rate Log Loss:** 0.68607 (diff: -0.00313)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 951 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 938 | 56.7% | 55.1% | -1.6% |
| 58.0-60.0% | 465 | 58.9% | 59.8% | +0.9% |
| 60.0%+ | 367 | 62.3% | 62.7% | +0.4% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24632 vs **Base Rate Brier:** 0.24756 (diff: -0.00124)
- **Model Log Loss:** 0.68575 vs **Base Rate Log Loss:** 0.68825 (diff: -0.00250)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 263 | 47.7% | 49.0% | +1.4% |
| 50.0-52.5% | 432 | 51.5% | 50.7% | -0.8% |
| 52.5-55.5% | 1029 | 54.1% | 55.2% | +1.1% |
| 55.5-58.0% | 835 | 56.6% | 55.0% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 347
- **Empirical Transfer Weight (OLS w/ intercept):** **-0.008 ± 0.979** (intercept: `-0.133`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3717
- **RMSE (Weight=0.40 / Current):** 2.3704
- **RMSE (OLS Fit w/ Intercept):** 2.3680