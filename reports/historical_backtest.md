# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3119
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.862 goals
**Average settled total:** 6.201 | **Average fair_total:** 6.185

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1040 | 5.98 | 6.00 | 52.3 |
| Middle third | 1039 | 6.17 | 6.17 | 54.8 |
| High third | 1040 | 6.40 | 6.43 | 61.2 |

- **High third minus Low third (Over 5.5 hit %):** +8.8 points (95% bootstrap CI [+4.6, +13.0])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.1%
- **Base rate Under 6.5:** 54.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1040 | 5.98 | 6.00 | 41.8 |
| Middle third | 1039 | 6.17 | 6.17 | 44.8 |
| High third | 1040 | 6.40 | 6.43 | 48.8 |

- **High third minus Low third (Over 6.5 hit %):** +7.0 points (95% bootstrap CI [+2.5, +11.0])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24464 vs **Base Rate Brier:** 0.24631 (diff: -0.00167)
- **Model Log Loss:** 0.68233 vs **Base Rate Log Loss:** 0.68575 (diff: -0.00342)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 951 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 940 | 56.7% | 55.2% | -1.5% |
| 58.0-60.0% | 466 | 58.9% | 59.7% | +0.7% |
| 60.0%+ | 378 | 62.3% | 63.5% | +1.2% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24631 vs **Base Rate Brier:** 0.24764 (diff: -0.00133)
- **Model Log Loss:** 0.68572 vs **Base Rate Log Loss:** 0.68842 (diff: -0.00270)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 273 | 47.7% | 48.4% | +0.7% |
| 50.0-52.5% | 434 | 51.5% | 50.7% | -0.8% |
| 52.5-55.5% | 1031 | 54.1% | 55.2% | +1.1% |
| 55.5-58.0% | 835 | 56.6% | 55.0% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 361
- **Empirical Transfer Weight (OLS w/ intercept):** **0.104 ± 0.959** (intercept: `-0.081`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3707
- **RMSE (Weight=0.40 / Current):** 2.3697
- **RMSE (OLS Fit w/ Intercept):** 2.3688