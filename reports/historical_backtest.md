# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3235
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.859 goals
**Average settled total:** 6.201 | **Average fair_total:** 6.198

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1079 | 5.98 | 5.97 | 51.7 |
| Middle third | 1078 | 6.18 | 6.20 | 55.8 |
| High third | 1078 | 6.43 | 6.43 | 60.9 |

- **High third minus Low third (Over 5.5 hit %):** +9.2 points (95% bootstrap CI [+5.1, +13.5])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.3%
- **Base rate Under 6.5:** 54.7%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1079 | 5.98 | 5.97 | 41.1 |
| Middle third | 1078 | 6.18 | 6.20 | 45.5 |
| High third | 1078 | 6.43 | 6.43 | 49.2 |

- **High third minus Low third (Over 6.5 hit %):** +8.0 points (95% bootstrap CI [+4.2, +12.3])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24470 vs **Base Rate Brier:** 0.24623 (diff: -0.00154)
- **Model Log Loss:** 0.68246 vs **Base Rate Log Loss:** 0.68560 (diff: -0.00314)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 953 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 945 | 56.7% | 55.0% | -1.7% |
| 58.0-60.0% | 477 | 58.9% | 60.0% | +1.0% |
| 60.0%+ | 476 | 62.5% | 62.4% | -0.1% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24641 vs **Base Rate Brier:** 0.24775 (diff: -0.00134)
- **Model Log Loss:** 0.68593 vs **Base Rate Log Loss:** 0.68864 (diff: -0.00271)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 358 | 47.6% | 48.3% | +0.8% |
| 50.0-52.5% | 456 | 51.4% | 51.1% | -0.3% |
| 52.5-55.5% | 1038 | 54.1% | 55.2% | +1.1% |
| 55.5-58.0% | 836 | 56.6% | 55.0% | -1.6% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 473
- **Empirical Transfer Weight (OLS w/ intercept):** **0.461 ± 0.812** (intercept: `-0.114`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3558
- **RMSE (Weight=0.40 / Current):** 2.3526
- **RMSE (OLS Fit w/ Intercept):** 2.3495