# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3208
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.858 goals
**Average settled total:** 6.199 | **Average fair_total:** 6.195

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1070 | 5.98 | 5.99 | 52.0 |
| Middle third | 1069 | 6.18 | 6.18 | 55.3 |
| High third | 1069 | 6.42 | 6.43 | 61.2 |

- **High third minus Low third (Over 5.5 hit %):** +9.2 points (95% bootstrap CI [+5.3, +13.1])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1070 | 5.98 | 5.99 | 41.4 |
| Middle third | 1069 | 6.18 | 6.18 | 45.0 |
| High third | 1069 | 6.42 | 6.43 | 49.3 |

- **High third minus Low third (Over 6.5 hit %):** +7.9 points (95% bootstrap CI [+3.7, +11.7])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24463 vs **Base Rate Brier:** 0.24623 (diff: -0.00160)
- **Model Log Loss:** 0.68233 vs **Base Rate Log Loss:** 0.68559 (diff: -0.00325)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 953 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 945 | 56.7% | 55.0% | -1.7% |
| 58.0-60.0% | 475 | 58.9% | 59.8% | +0.9% |
| 60.0%+ | 451 | 62.4% | 63.0% | +0.6% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24637 vs **Base Rate Brier:** 0.24773 (diff: -0.00135)
- **Model Log Loss:** 0.68586 vs **Base Rate Log Loss:** 0.68859 (diff: -0.00273)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 336 | 47.6% | 48.2% | +0.6% |
| 50.0-52.5% | 451 | 51.4% | 51.0% | -0.4% |
| 52.5-55.5% | 1038 | 54.1% | 55.2% | +1.1% |
| 55.5-58.0% | 836 | 56.6% | 55.0% | -1.6% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 446
- **Empirical Transfer Weight (OLS w/ intercept):** **0.253 ± 0.840** (intercept: `-0.130`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3477
- **RMSE (Weight=0.40 / Current):** 2.3452
- **RMSE (OLS Fit w/ Intercept):** 2.3422