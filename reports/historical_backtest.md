# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3199
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.86 goals
**Average settled total:** 6.198 | **Average fair_total:** 6.194

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1067 | 5.98 | 5.99 | 52.1 |
| Middle third | 1066 | 6.18 | 6.18 | 55.3 |
| High third | 1066 | 6.42 | 6.42 | 61.1 |

- **High third minus Low third (Over 5.5 hit %):** +9.0 points (95% bootstrap CI [+4.6, +13.0])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1067 | 5.98 | 5.99 | 41.5 |
| Middle third | 1066 | 6.18 | 6.18 | 45.0 |
| High third | 1066 | 6.42 | 6.42 | 49.1 |

- **High third minus Low third (Over 6.5 hit %):** +7.5 points (95% bootstrap CI [+3.3, +11.5])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24464 vs **Base Rate Brier:** 0.24623 (diff: -0.00159)
- **Model Log Loss:** 0.68235 vs **Base Rate Log Loss:** 0.68558 (diff: -0.00323)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 953 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 944 | 56.7% | 55.1% | -1.6% |
| 58.0-60.0% | 474 | 58.9% | 59.7% | +0.8% |
| 60.0%+ | 444 | 62.4% | 63.1% | +0.7% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24639 vs **Base Rate Brier:** 0.24770 (diff: -0.00131)
- **Model Log Loss:** 0.68589 vs **Base Rate Log Loss:** 0.68854 (diff: -0.00264)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 330 | 47.6% | 48.5% | +0.9% |
| 50.0-52.5% | 449 | 51.4% | 51.0% | -0.4% |
| 52.5-55.5% | 1037 | 54.1% | 55.2% | +1.0% |
| 55.5-58.0% | 836 | 56.6% | 55.0% | -1.6% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 438
- **Empirical Transfer Weight (OLS w/ intercept):** **0.224 ± 0.855** (intercept: `-0.134`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3610
- **RMSE (Weight=0.40 / Current):** 2.3586
- **RMSE (OLS Fit w/ Intercept):** 2.3556