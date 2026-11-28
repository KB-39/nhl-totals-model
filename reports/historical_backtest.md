# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3038
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.855 goals
**Average settled total:** 6.196 | **Average fair_total:** 6.176

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1013 | 5.98 | 5.99 | 52.2 |
| Middle third | 1012 | 6.17 | 6.16 | 54.2 |
| High third | 1013 | 6.39 | 6.44 | 61.8 |

- **High third minus Low third (Over 5.5 hit %):** +9.6 points (95% bootstrap CI [+5.5, +13.8])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1013 | 5.98 | 5.99 | 41.9 |
| Middle third | 1012 | 6.17 | 6.16 | 44.2 |
| High third | 1013 | 6.39 | 6.44 | 49.5 |

- **High third minus Low third (Over 6.5 hit %):** +7.6 points (95% bootstrap CI [+3.6, +11.7])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24443 vs **Base Rate Brier:** 0.24629 (diff: -0.00186)
- **Model Log Loss:** 0.68189 vs **Base Rate Log Loss:** 0.68571 (diff: -0.00382)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 949 | 54.2% | 55.1% | +0.9% |
| 55.5-58.0% | 931 | 56.7% | 55.2% | -1.5% |
| 58.0-60.0% | 455 | 58.9% | 60.0% | +1.1% |
| 60.0%+ | 319 | 62.2% | 64.9% | +2.7% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24620 vs **Base Rate Brier:** 0.24766 (diff: -0.00146)
- **Model Log Loss:** 0.68550 vs **Base Rate Log Loss:** 0.68846 (diff: -0.00296)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 222 | 47.8% | 46.8% | -1.0% |
| 50.0-52.5% | 415 | 51.5% | 50.6% | -0.9% |
| 52.5-55.5% | 1021 | 54.1% | 55.1% | +1.0% |
| 55.5-58.0% | 834 | 56.6% | 54.9% | -1.7% |
| 58.0-60.0% | 394 | 58.9% | 59.6% | +0.8% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 280
- **Empirical Transfer Weight (OLS w/ intercept):** **-0.121 ± 1.045** (intercept: `-0.085`)
- **RMSE (Weight=0.00 / No Goalies):** 2.2893
- **RMSE (Weight=0.40 / Current):** 2.2893
- **RMSE (OLS Fit w/ Intercept):** 2.2880