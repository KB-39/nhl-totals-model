# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3023
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.854 goals
**Average settled total:** 6.196 | **Average fair_total:** 6.174

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1008 | 5.98 | 5.99 | 52.1 |
| Middle third | 1007 | 6.16 | 6.16 | 54.4 |
| High third | 1008 | 6.38 | 6.44 | 61.7 |

- **High third minus Low third (Over 5.5 hit %):** +9.6 points (95% bootstrap CI [+5.4, +14.0])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.1%
- **Base rate Under 6.5:** 54.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1008 | 5.98 | 5.99 | 41.7 |
| Middle third | 1007 | 6.16 | 6.16 | 44.3 |
| High third | 1008 | 6.38 | 6.44 | 49.4 |

- **High third minus Low third (Over 6.5 hit %):** +7.7 points (95% bootstrap CI [+3.4, +11.7])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24441 vs **Base Rate Brier:** 0.24632 (diff: -0.00190)
- **Model Log Loss:** 0.68185 vs **Base Rate Log Loss:** 0.68576 (diff: -0.00391)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 949 | 54.2% | 55.1% | +0.9% |
| 55.5-58.0% | 931 | 56.7% | 55.2% | -1.5% |
| 58.0-60.0% | 451 | 58.9% | 59.6% | +0.7% |
| 60.0%+ | 308 | 62.1% | 65.6% | +3.5% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24617 vs **Base Rate Brier:** 0.24762 (diff: -0.00145)
- **Model Log Loss:** 0.68545 vs **Base Rate Log Loss:** 0.68838 (diff: -0.00293)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 212 | 47.8% | 46.7% | -1.1% |
| 50.0-52.5% | 412 | 51.5% | 50.7% | -0.7% |
| 52.5-55.5% | 1019 | 54.1% | 55.2% | +1.0% |
| 55.5-58.0% | 834 | 56.6% | 54.9% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 277
- **Empirical Transfer Weight (OLS w/ intercept):** **-0.162 ± 1.052** (intercept: `-0.088`)
- **RMSE (Weight=0.00 / No Goalies):** 2.2918
- **RMSE (Weight=0.40 / Current):** 2.2920
- **RMSE (OLS Fit w/ Intercept):** 2.2906