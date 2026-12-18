# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3182
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.863 goals
**Average settled total:** 6.197 | **Average fair_total:** 6.192

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1061 | 5.98 | 5.99 | 52.0 |
| Middle third | 1060 | 6.18 | 6.18 | 55.2 |
| High third | 1061 | 6.42 | 6.43 | 61.0 |

- **High third minus Low third (Over 5.5 hit %):** +9.0 points (95% bootstrap CI [+4.9, +13.1])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1061 | 5.98 | 5.99 | 41.4 |
| Middle third | 1060 | 6.18 | 6.18 | 45.2 |
| High third | 1061 | 6.42 | 6.43 | 49.0 |

- **High third minus Low third (Over 6.5 hit %):** +7.6 points (95% bootstrap CI [+3.9, +12.1])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24478 vs **Base Rate Brier:** 0.24632 (diff: -0.00154)
- **Model Log Loss:** 0.68264 vs **Base Rate Log Loss:** 0.68577 (diff: -0.00314)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 953 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 943 | 56.7% | 55.1% | -1.6% |
| 58.0-60.0% | 472 | 58.9% | 59.7% | +0.8% |
| 60.0%+ | 430 | 62.4% | 62.6% | +0.2% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24638 vs **Base Rate Brier:** 0.24769 (diff: -0.00131)
- **Model Log Loss:** 0.68587 vs **Base Rate Log Loss:** 0.68852 (diff: -0.00264)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 320 | 47.6% | 48.8% | +1.1% |
| 50.0-52.5% | 443 | 51.4% | 50.8% | -0.7% |
| 52.5-55.5% | 1036 | 54.1% | 55.1% | +1.0% |
| 55.5-58.0% | 836 | 56.6% | 55.0% | -1.6% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 421
- **Empirical Transfer Weight (OLS w/ intercept):** **0.372 ± 0.875** (intercept: `-0.120`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3828
- **RMSE (Weight=0.40 / Current):** 2.3800
- **RMSE (OLS Fit w/ Intercept):** 2.3771