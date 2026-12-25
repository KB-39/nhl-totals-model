# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3224
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.859 goals
**Average settled total:** 6.201 | **Average fair_total:** 6.197

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.2%
- **Base rate Under 5.5:** 43.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1075 | 5.98 | 5.98 | 51.8 |
| Middle third | 1074 | 6.18 | 6.19 | 55.5 |
| High third | 1075 | 6.43 | 6.44 | 61.2 |

- **High third minus Low third (Over 5.5 hit %):** +9.4 points (95% bootstrap CI [+5.0, +13.7])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.3%
- **Base rate Under 6.5:** 54.7%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1075 | 5.98 | 5.98 | 41.2 |
| Middle third | 1074 | 6.18 | 6.19 | 45.3 |
| High third | 1075 | 6.43 | 6.44 | 49.4 |

- **High third minus Low third (Over 6.5 hit %):** +8.2 points (95% bootstrap CI [+4.1, +12.4])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24457 vs **Base Rate Brier:** 0.24619 (diff: -0.00162)
- **Model Log Loss:** 0.68220 vs **Base Rate Log Loss:** 0.68551 (diff: -0.00330)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 953 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 945 | 56.7% | 55.0% | -1.7% |
| 58.0-60.0% | 477 | 58.9% | 60.0% | +1.0% |
| 60.0%+ | 465 | 62.4% | 62.8% | +0.4% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24636 vs **Base Rate Brier:** 0.24778 (diff: -0.00142)
- **Model Log Loss:** 0.68584 vs **Base Rate Log Loss:** 0.68870 (diff: -0.00286)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 349 | 47.6% | 48.1% | +0.5% |
| 50.0-52.5% | 454 | 51.4% | 50.9% | -0.5% |
| 52.5-55.5% | 1038 | 54.1% | 55.2% | +1.1% |
| 55.5-58.0% | 836 | 56.6% | 55.0% | -1.6% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 462
- **Empirical Transfer Weight (OLS w/ intercept):** **0.536 ± 0.826** (intercept: `-0.095`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3565
- **RMSE (Weight=0.40 / Current):** 2.3533
- **RMSE (OLS Fit w/ Intercept):** 2.3507