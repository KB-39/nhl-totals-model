# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3109
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.863 goals
**Average settled total:** 6.195 | **Average fair_total:** 6.184

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 55.9%
- **Base rate Under 5.5:** 44.1%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1037 | 5.98 | 6.00 | 52.3 |
| Middle third | 1036 | 6.17 | 6.18 | 54.9 |
| High third | 1036 | 6.40 | 6.41 | 60.6 |

- **High third minus Low third (Over 5.5 hit %):** +8.4 points (95% bootstrap CI [+4.2, +12.7])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.0%
- **Base rate Under 6.5:** 55.0%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1037 | 5.98 | 6.00 | 41.9 |
| Middle third | 1036 | 6.17 | 6.18 | 44.9 |
| High third | 1036 | 6.40 | 6.41 | 48.4 |

- **High third minus Low third (Over 6.5 hit %):** +6.5 points (95% bootstrap CI [+2.3, +10.7])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24495 vs **Base Rate Brier:** 0.24648 (diff: -0.00153)
- **Model Log Loss:** 0.68297 vs **Base Rate Log Loss:** 0.68609 (diff: -0.00312)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 951 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 938 | 56.7% | 55.1% | -1.6% |
| 58.0-60.0% | 466 | 58.9% | 59.7% | +0.7% |
| 60.0%+ | 370 | 62.3% | 62.7% | +0.4% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24634 vs **Base Rate Brier:** 0.24753 (diff: -0.00119)
- **Model Log Loss:** 0.68579 vs **Base Rate Log Loss:** 0.68820 (diff: -0.00241)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 265 | 47.7% | 49.4% | +1.8% |
| 50.0-52.5% | 434 | 51.5% | 50.7% | -0.8% |
| 52.5-55.5% | 1029 | 54.1% | 55.2% | +1.1% |
| 55.5-58.0% | 835 | 56.6% | 55.0% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 351
- **Empirical Transfer Weight (OLS w/ intercept):** **0.037 ± 0.968** (intercept: `-0.130`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3796
- **RMSE (Weight=0.40 / Current):** 2.3782
- **RMSE (OLS Fit w/ Intercept):** 2.3759