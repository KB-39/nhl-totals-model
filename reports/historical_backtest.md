# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3071
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.86 goals
**Average settled total:** 6.192 | **Average fair_total:** 6.18

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 55.9%
- **Base rate Under 5.5:** 44.1%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1024 | 5.98 | 5.99 | 52.1 |
| Middle third | 1023 | 6.17 | 6.17 | 54.7 |
| High third | 1024 | 6.39 | 6.41 | 60.8 |

- **High third minus Low third (Over 5.5 hit %):** +8.7 points (95% bootstrap CI [+4.2, +12.9])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.1%
- **Base rate Under 6.5:** 54.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1024 | 5.98 | 5.99 | 41.8 |
| Middle third | 1023 | 6.17 | 6.17 | 44.6 |
| High third | 1024 | 6.39 | 6.41 | 48.8 |

- **High third minus Low third (Over 6.5 hit %):** +7.0 points (95% bootstrap CI [+2.6, +11.2])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24497 vs **Base Rate Brier:** 0.24651 (diff: -0.00153)
- **Model Log Loss:** 0.68302 vs **Base Rate Log Loss:** 0.68614 (diff: -0.00313)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 951 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 934 | 56.7% | 55.1% | -1.6% |
| 58.0-60.0% | 459 | 58.9% | 59.7% | +0.8% |
| 60.0%+ | 343 | 62.2% | 63.0% | +0.7% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24632 vs **Base Rate Brier:** 0.24757 (diff: -0.00125)
- **Model Log Loss:** 0.68575 vs **Base Rate Log Loss:** 0.68827 (diff: -0.00252)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 241 | 47.7% | 49.0% | +1.2% |
| 50.0-52.5% | 424 | 51.5% | 50.5% | -1.0% |
| 52.5-55.5% | 1025 | 54.1% | 55.1% | +1.0% |
| 55.5-58.0% | 835 | 56.6% | 55.0% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 313
- **Empirical Transfer Weight (OLS w/ intercept):** **-0.023 ± 1.015** (intercept: `-0.146`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3376
- **RMSE (Weight=0.40 / Current):** 2.3362
- **RMSE (OLS Fit w/ Intercept):** 2.3332