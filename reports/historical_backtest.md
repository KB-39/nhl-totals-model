# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3213
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.859 goals
**Average settled total:** 6.2 | **Average fair_total:** 6.195

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1071 | 5.98 | 5.98 | 51.9 |
| Middle third | 1071 | 6.18 | 6.18 | 55.2 |
| High third | 1071 | 6.42 | 6.44 | 61.3 |

- **High third minus Low third (Over 5.5 hit %):** +9.4 points (95% bootstrap CI [+5.3, +13.4])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1071 | 5.98 | 5.98 | 41.4 |
| Middle third | 1071 | 6.18 | 6.18 | 44.9 |
| High third | 1071 | 6.42 | 6.44 | 49.4 |

- **High third minus Low third (Over 6.5 hit %):** +8.0 points (95% bootstrap CI [+3.9, +12.3])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24463 vs **Base Rate Brier:** 0.24622 (diff: -0.00159)
- **Model Log Loss:** 0.68233 vs **Base Rate Log Loss:** 0.68557 (diff: -0.00324)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 953 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 945 | 56.7% | 55.0% | -1.7% |
| 58.0-60.0% | 476 | 58.9% | 59.9% | +0.9% |
| 60.0%+ | 455 | 62.4% | 62.9% | +0.5% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24639 vs **Base Rate Brier:** 0.24772 (diff: -0.00132)
- **Model Log Loss:** 0.68590 vs **Base Rate Log Loss:** 0.68858 (diff: -0.00268)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 339 | 47.6% | 48.4% | +0.7% |
| 50.0-52.5% | 453 | 51.4% | 51.0% | -0.4% |
| 52.5-55.5% | 1038 | 54.1% | 55.2% | +1.1% |
| 55.5-58.0% | 836 | 56.6% | 55.0% | -1.6% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 451
- **Empirical Transfer Weight (OLS w/ intercept):** **0.443 ± 0.839** (intercept: `-0.108`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3564
- **RMSE (Weight=0.40 / Current):** 2.3534
- **RMSE (OLS Fit w/ Intercept):** 2.3507