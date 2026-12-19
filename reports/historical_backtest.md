# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3190
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.861 goals
**Average settled total:** 6.198 | **Average fair_total:** 6.193

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1064 | 5.98 | 5.99 | 52.1 |
| Middle third | 1063 | 6.18 | 6.18 | 55.3 |
| High third | 1063 | 6.42 | 6.42 | 61.0 |

- **High third minus Low third (Over 5.5 hit %):** +8.9 points (95% bootstrap CI [+4.7, +13.1])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1064 | 5.98 | 5.99 | 41.4 |
| Middle third | 1063 | 6.18 | 6.18 | 45.2 |
| High third | 1063 | 6.42 | 6.42 | 48.9 |

- **High third minus Low third (Over 6.5 hit %):** +7.5 points (95% bootstrap CI [+3.4, +11.7])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24469 vs **Base Rate Brier:** 0.24626 (diff: -0.00157)
- **Model Log Loss:** 0.68245 vs **Base Rate Log Loss:** 0.68566 (diff: -0.00320)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 953 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 943 | 56.7% | 55.1% | -1.6% |
| 58.0-60.0% | 474 | 58.9% | 59.7% | +0.8% |
| 60.0%+ | 436 | 62.4% | 62.8% | +0.4% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24638 vs **Base Rate Brier:** 0.24770 (diff: -0.00132)
- **Model Log Loss:** 0.68587 vs **Base Rate Log Loss:** 0.68854 (diff: -0.00267)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 323 | 47.6% | 48.6% | +1.0% |
| 50.0-52.5% | 448 | 51.4% | 50.9% | -0.5% |
| 52.5-55.5% | 1036 | 54.1% | 55.1% | +1.0% |
| 55.5-58.0% | 836 | 56.6% | 55.0% | -1.6% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 429
- **Empirical Transfer Weight (OLS w/ intercept):** **0.423 ± 0.863** (intercept: `-0.112`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3662
- **RMSE (Weight=0.40 / Current):** 2.3632
- **RMSE (OLS Fit w/ Intercept):** 2.3605