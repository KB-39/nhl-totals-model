# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3133
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.863 goals
**Average settled total:** 6.201 | **Average fair_total:** 6.187

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1045 | 5.98 | 6.00 | 52.2 |
| Middle third | 1044 | 6.17 | 6.18 | 55.1 |
| High third | 1044 | 6.41 | 6.43 | 61.0 |

- **High third minus Low third (Over 5.5 hit %):** +8.8 points (95% bootstrap CI [+4.5, +12.7])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1045 | 5.98 | 6.00 | 41.8 |
| Middle third | 1044 | 6.17 | 6.18 | 44.9 |
| High third | 1044 | 6.41 | 6.43 | 48.8 |

- **High third minus Low third (Over 6.5 hit %):** +6.9 points (95% bootstrap CI [+2.4, +11.1])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24458 vs **Base Rate Brier:** 0.24626 (diff: -0.00169)
- **Model Log Loss:** 0.68221 vs **Base Rate Log Loss:** 0.68566 (diff: -0.00345)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 951 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 941 | 56.7% | 55.2% | -1.5% |
| 58.0-60.0% | 468 | 58.9% | 59.8% | +0.9% |
| 60.0%+ | 389 | 62.3% | 63.5% | +1.2% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24634 vs **Base Rate Brier:** 0.24766 (diff: -0.00132)
- **Model Log Loss:** 0.68579 vs **Base Rate Log Loss:** 0.68846 (diff: -0.00267)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 283 | 47.7% | 48.8% | +1.1% |
| 50.0-52.5% | 436 | 51.5% | 50.5% | -1.0% |
| 52.5-55.5% | 1033 | 54.1% | 55.2% | +1.1% |
| 55.5-58.0% | 835 | 56.6% | 55.0% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 374
- **Empirical Transfer Weight (OLS w/ intercept):** **-0.215 ± 0.943** (intercept: `-0.121`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3773
- **RMSE (Weight=0.40 / Current):** 2.3771
- **RMSE (OLS Fit w/ Intercept):** 2.3750