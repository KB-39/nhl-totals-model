# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3273
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.855 goals
**Average settled total:** 6.204 | **Average fair_total:** 6.202

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.2%
- **Base rate Under 5.5:** 43.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1091 | 5.99 | 5.98 | 51.8 |
| Middle third | 1091 | 6.18 | 6.19 | 55.5 |
| High third | 1091 | 6.44 | 6.45 | 61.4 |

- **High third minus Low third (Over 5.5 hit %):** +9.6 points (95% bootstrap CI [+5.5, +13.8])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.3%
- **Base rate Under 6.5:** 54.7%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1091 | 5.99 | 5.98 | 41.2 |
| Middle third | 1091 | 6.18 | 6.19 | 45.5 |
| High third | 1091 | 6.44 | 6.45 | 49.3 |

- **High third minus Low third (Over 6.5 hit %):** +8.1 points (95% bootstrap CI [+3.8, +12.6])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24445 vs **Base Rate Brier:** 0.24610 (diff: -0.00164)
- **Model Log Loss:** 0.68196 vs **Base Rate Log Loss:** 0.68532 (diff: -0.00336)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 953 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 946 | 56.7% | 55.1% | -1.6% |
| 58.0-60.0% | 484 | 58.9% | 59.7% | +0.8% |
| 60.0%+ | 506 | 62.5% | 62.8% | +0.4% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24646 vs **Base Rate Brier:** 0.24783 (diff: -0.00137)
- **Model Log Loss:** 0.68604 vs **Base Rate Log Loss:** 0.68880 (diff: -0.00276)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 381 | 47.5% | 48.0% | +0.5% |
| 50.0-52.5% | 470 | 51.4% | 51.3% | -0.1% |
| 52.5-55.5% | 1039 | 54.1% | 55.1% | +1.0% |
| 55.5-58.0% | 836 | 56.6% | 55.0% | -1.6% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 511
- **Empirical Transfer Weight (OLS w/ intercept):** **0.573 ± 0.774** (intercept: `-0.091`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3254
- **RMSE (Weight=0.40 / Current):** 2.3220
- **RMSE (OLS Fit w/ Intercept):** 2.3193