# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3068
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.858 goals
**Average settled total:** 6.192 | **Average fair_total:** 6.18

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 55.9%
- **Base rate Under 5.5:** 44.1%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1023 | 5.98 | 5.99 | 52.1 |
| Middle third | 1022 | 6.17 | 6.17 | 54.7 |
| High third | 1023 | 6.39 | 6.42 | 61.0 |

- **High third minus Low third (Over 5.5 hit %):** +8.9 points (95% bootstrap CI [+4.7, +12.8])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.1%
- **Base rate Under 6.5:** 54.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1023 | 5.98 | 5.99 | 41.7 |
| Middle third | 1022 | 6.17 | 6.17 | 44.5 |
| High third | 1023 | 6.39 | 6.42 | 49.0 |

- **High third minus Low third (Over 6.5 hit %):** +7.2 points (95% bootstrap CI [+3.0, +11.4])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24491 vs **Base Rate Brier:** 0.24648 (diff: -0.00157)
- **Model Log Loss:** 0.68288 vs **Base Rate Log Loss:** 0.68609 (diff: -0.00322)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 951 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 934 | 56.7% | 55.1% | -1.6% |
| 58.0-60.0% | 459 | 58.9% | 59.7% | +0.8% |
| 60.0%+ | 340 | 62.2% | 63.2% | +1.0% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24630 vs **Base Rate Brier:** 0.24758 (diff: -0.00128)
- **Model Log Loss:** 0.68572 vs **Base Rate Log Loss:** 0.68829 (diff: -0.00258)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 238 | 47.7% | 48.7% | +1.0% |
| 50.0-52.5% | 424 | 51.5% | 50.5% | -1.0% |
| 52.5-55.5% | 1025 | 54.1% | 55.1% | +1.0% |
| 55.5-58.0% | 835 | 56.6% | 55.0% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 310
- **Empirical Transfer Weight (OLS w/ intercept):** **-0.076 ± 1.015** (intercept: `-0.150`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3246
- **RMSE (Weight=0.40 / Current):** 2.3233
- **RMSE (OLS Fit w/ Intercept):** 2.3202