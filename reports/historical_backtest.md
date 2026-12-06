# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3099
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.863 goals
**Average settled total:** 6.195 | **Average fair_total:** 6.183

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 55.9%
- **Base rate Under 5.5:** 44.1%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1033 | 5.98 | 5.99 | 52.2 |
| Middle third | 1033 | 6.17 | 6.18 | 54.9 |
| High third | 1033 | 6.40 | 6.42 | 60.7 |

- **High third minus Low third (Over 5.5 hit %):** +8.5 points (95% bootstrap CI [+4.2, +12.9])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.0%
- **Base rate Under 6.5:** 55.0%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1033 | 5.98 | 5.99 | 41.7 |
| Middle third | 1033 | 6.17 | 6.18 | 44.8 |
| High third | 1033 | 6.40 | 6.42 | 48.6 |

- **High third minus Low third (Over 6.5 hit %):** +6.9 points (95% bootstrap CI [+2.4, +11.2])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24498 vs **Base Rate Brier:** 0.24649 (diff: -0.00152)
- **Model Log Loss:** 0.68302 vs **Base Rate Log Loss:** 0.68612 (diff: -0.00310)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 951 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 938 | 56.7% | 55.1% | -1.6% |
| 58.0-60.0% | 463 | 58.9% | 59.8% | +0.9% |
| 60.0%+ | 363 | 62.3% | 62.5% | +0.3% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24633 vs **Base Rate Brier:** 0.24755 (diff: -0.00122)
- **Model Log Loss:** 0.68577 vs **Base Rate Log Loss:** 0.68823 (diff: -0.00246)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 259 | 47.7% | 49.4% | +1.7% |
| 50.0-52.5% | 430 | 51.5% | 50.5% | -1.0% |
| 52.5-55.5% | 1029 | 54.1% | 55.2% | +1.1% |
| 55.5-58.0% | 835 | 56.6% | 55.0% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 341
- **Empirical Transfer Weight (OLS w/ intercept):** **0.054 ± 0.989** (intercept: `-0.125`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3786
- **RMSE (Weight=0.40 / Current):** 2.3771
- **RMSE (OLS Fit w/ Intercept):** 2.3750