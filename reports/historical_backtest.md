# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3137
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.863 goals
**Average settled total:** 6.201 | **Average fair_total:** 6.187

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1046 | 5.98 | 6.00 | 52.3 |
| Middle third | 1045 | 6.17 | 6.18 | 55.1 |
| High third | 1046 | 6.41 | 6.42 | 60.9 |

- **High third minus Low third (Over 5.5 hit %):** +8.6 points (95% bootstrap CI [+4.4, +13.0])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1046 | 5.98 | 6.00 | 41.9 |
| Middle third | 1045 | 6.17 | 6.18 | 44.9 |
| High third | 1046 | 6.41 | 6.42 | 48.8 |

- **High third minus Low third (Over 6.5 hit %):** +6.9 points (95% bootstrap CI [+2.7, +11.3])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24464 vs **Base Rate Brier:** 0.24627 (diff: -0.00163)
- **Model Log Loss:** 0.68234 vs **Base Rate Log Loss:** 0.68568 (diff: -0.00333)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 951 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 941 | 56.7% | 55.2% | -1.5% |
| 58.0-60.0% | 469 | 58.9% | 59.9% | +1.0% |
| 60.0%+ | 392 | 62.3% | 63.3% | +0.9% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24638 vs **Base Rate Brier:** 0.24767 (diff: -0.00129)
- **Model Log Loss:** 0.68587 vs **Base Rate Log Loss:** 0.68848 (diff: -0.00260)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 286 | 47.6% | 49.0% | +1.3% |
| 50.0-52.5% | 437 | 51.5% | 50.3% | -1.1% |
| 52.5-55.5% | 1033 | 54.1% | 55.2% | +1.1% |
| 55.5-58.0% | 835 | 56.6% | 55.0% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 378
- **Empirical Transfer Weight (OLS w/ intercept):** **-0.116 ± 0.938** (intercept: `-0.114`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3743
- **RMSE (Weight=0.40 / Current):** 2.3738
- **RMSE (OLS Fit w/ Intercept):** 2.3720