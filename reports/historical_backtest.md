# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3265
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.855 goals
**Average settled total:** 6.202 | **Average fair_total:** 6.201

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.2%
- **Base rate Under 5.5:** 43.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1089 | 5.99 | 5.97 | 51.7 |
| Middle third | 1088 | 6.18 | 6.19 | 55.8 |
| High third | 1088 | 6.44 | 6.44 | 61.1 |

- **High third minus Low third (Over 5.5 hit %):** +9.4 points (95% bootstrap CI [+5.1, +13.6])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.3%
- **Base rate Under 6.5:** 54.7%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1089 | 5.99 | 5.97 | 41.1 |
| Middle third | 1088 | 6.18 | 6.19 | 45.7 |
| High third | 1088 | 6.44 | 6.44 | 49.1 |

- **High third minus Low third (Over 6.5 hit %):** +7.9 points (95% bootstrap CI [+3.6, +12.3])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24457 vs **Base Rate Brier:** 0.24615 (diff: -0.00159)
- **Model Log Loss:** 0.68220 vs **Base Rate Log Loss:** 0.68543 (diff: -0.00324)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 953 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 946 | 56.7% | 55.1% | -1.6% |
| 58.0-60.0% | 483 | 58.9% | 59.6% | +0.7% |
| 60.0%+ | 499 | 62.5% | 62.7% | +0.2% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24648 vs **Base Rate Brier:** 0.24779 (diff: -0.00131)
- **Model Log Loss:** 0.68608 vs **Base Rate Log Loss:** 0.68872 (diff: -0.00264)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 376 | 47.5% | 48.1% | +0.6% |
| 50.0-52.5% | 467 | 51.4% | 51.4% | -0.0% |
| 52.5-55.5% | 1039 | 54.1% | 55.1% | +1.0% |
| 55.5-58.0% | 836 | 56.6% | 55.0% | -1.6% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 503
- **Empirical Transfer Weight (OLS w/ intercept):** **0.437 ± 0.777** (intercept: `-0.118`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3233
- **RMSE (Weight=0.40 / Current):** 2.3200
- **RMSE (OLS Fit w/ Intercept):** 2.3168