# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3008
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.855 goals
**Average settled total:** 6.195 | **Average fair_total:** 6.173

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.0%
- **Base rate Under 5.5:** 44.0%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1003 | 5.98 | 5.98 | 51.9 |
| Middle third | 1002 | 6.16 | 6.16 | 54.4 |
| High third | 1003 | 6.38 | 6.44 | 61.7 |

- **High third minus Low third (Over 5.5 hit %):** +9.8 points (95% bootstrap CI [+5.5, +14.0])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.1%
- **Base rate Under 6.5:** 54.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1003 | 5.98 | 5.98 | 41.5 |
| Middle third | 1002 | 6.16 | 6.16 | 44.3 |
| High third | 1003 | 6.38 | 6.44 | 49.7 |

- **High third minus Low third (Over 6.5 hit %):** +8.2 points (95% bootstrap CI [+3.9, +12.6])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24452 vs **Base Rate Brier:** 0.24638 (diff: -0.00185)
- **Model Log Loss:** 0.68208 vs **Base Rate Log Loss:** 0.68589 (diff: -0.00380)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 949 | 54.2% | 55.1% | +0.9% |
| 55.5-58.0% | 930 | 56.7% | 55.2% | -1.5% |
| 58.0-60.0% | 448 | 58.9% | 59.8% | +0.9% |
| 60.0%+ | 297 | 62.1% | 65.3% | +3.3% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24612 vs **Base Rate Brier:** 0.24764 (diff: -0.00153)
- **Model Log Loss:** 0.68534 vs **Base Rate Log Loss:** 0.68843 (diff: -0.00309)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 202 | 47.9% | 46.0% | -1.9% |
| 50.0-52.5% | 409 | 51.5% | 50.4% | -1.1% |
| 52.5-55.5% | 1017 | 54.1% | 55.3% | +1.1% |
| 55.5-58.0% | 834 | 56.6% | 54.9% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 265
- **Empirical Transfer Weight (Slope on -net_GSAx):** **0.077 ± 0.878**
- **RMSE (Weight=0.00 / No Goalies):** 2.3149
- **RMSE (Weight=0.40 / Current):** 2.3155
- **RMSE (Weight=0.077 / Empirical Fit):** 2.3149