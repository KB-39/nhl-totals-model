# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3260
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.856 goals
**Average settled total:** 6.203 | **Average fair_total:** 6.201

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.2%
- **Base rate Under 5.5:** 43.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1087 | 5.99 | 5.98 | 51.8 |
| Middle third | 1086 | 6.18 | 6.19 | 55.7 |
| High third | 1087 | 6.44 | 6.44 | 61.2 |

- **High third minus Low third (Over 5.5 hit %):** +9.4 points (95% bootstrap CI [+5.2, +13.3])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.3%
- **Base rate Under 6.5:** 54.7%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1087 | 5.99 | 5.98 | 41.2 |
| Middle third | 1086 | 6.18 | 6.19 | 45.6 |
| High third | 1087 | 6.44 | 6.44 | 49.2 |

- **High third minus Low third (Over 6.5 hit %):** +8.0 points (95% bootstrap CI [+4.0, +12.2])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24451 vs **Base Rate Brier:** 0.24612 (diff: -0.00162)
- **Model Log Loss:** 0.68207 vs **Base Rate Log Loss:** 0.68537 (diff: -0.00330)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 953 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 946 | 56.7% | 55.1% | -1.6% |
| 58.0-60.0% | 482 | 58.9% | 59.8% | +0.8% |
| 60.0%+ | 495 | 62.5% | 62.8% | +0.4% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24645 vs **Base Rate Brier:** 0.24783 (diff: -0.00138)
- **Model Log Loss:** 0.68601 vs **Base Rate Log Loss:** 0.68879 (diff: -0.00278)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 372 | 47.5% | 47.8% | +0.3% |
| 50.0-52.5% | 466 | 51.4% | 51.3% | -0.1% |
| 52.5-55.5% | 1039 | 54.1% | 55.1% | +1.0% |
| 55.5-58.0% | 836 | 56.6% | 55.0% | -1.6% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 498
- **Empirical Transfer Weight (OLS w/ intercept):** **0.442 ± 0.787** (intercept: `-0.108`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3297
- **RMSE (Weight=0.40 / Current):** 2.3266
- **RMSE (OLS Fit w/ Intercept):** 2.3239