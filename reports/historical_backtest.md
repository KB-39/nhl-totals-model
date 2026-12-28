# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3242
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.858 goals
**Average settled total:** 6.199 | **Average fair_total:** 6.199

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.1%
- **Base rate Under 5.5:** 43.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1081 | 5.99 | 5.97 | 51.7 |
| Middle third | 1080 | 6.18 | 6.20 | 55.6 |
| High third | 1081 | 6.43 | 6.42 | 61.0 |

- **High third minus Low third (Over 5.5 hit %):** +9.3 points (95% bootstrap CI [+5.2, +13.5])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.2%
- **Base rate Under 6.5:** 54.8%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1081 | 5.99 | 5.97 | 41.1 |
| Middle third | 1080 | 6.18 | 6.20 | 45.5 |
| High third | 1081 | 6.43 | 6.42 | 49.1 |

- **High third minus Low third (Over 6.5 hit %):** +8.0 points (95% bootstrap CI [+3.9, +12.2])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24476 vs **Base Rate Brier:** 0.24627 (diff: -0.00151)
- **Model Log Loss:** 0.68260 vs **Base Rate Log Loss:** 0.68567 (diff: -0.00307)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 74 | 48.9% | 50.0% | +1.1% |
| 50.0-52.5% | 310 | 51.5% | 48.4% | -3.2% |
| 52.5-55.5% | 953 | 54.2% | 55.2% | +1.0% |
| 55.5-58.0% | 945 | 56.7% | 55.0% | -1.7% |
| 58.0-60.0% | 480 | 58.9% | 59.8% | +0.9% |
| 60.0%+ | 480 | 62.5% | 62.3% | -0.2% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24643 vs **Base Rate Brier:** 0.24771 (diff: -0.00128)
- **Model Log Loss:** 0.68597 vs **Base Rate Log Loss:** 0.68857 (diff: -0.00260)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 361 | 47.6% | 48.5% | +0.9% |
| 50.0-52.5% | 460 | 51.4% | 51.3% | -0.1% |
| 52.5-55.5% | 1038 | 54.1% | 55.2% | +1.1% |
| 55.5-58.0% | 836 | 56.6% | 55.0% | -1.6% |
| 58.0-60.0% | 395 | 58.9% | 59.7% | +0.9% |
| 60.0%+ | 152 | 61.3% | 63.2% | +1.9% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 480
- **Empirical Transfer Weight (OLS w/ intercept):** **0.523 ± 0.808** (intercept: `-0.123`)
- **RMSE (Weight=0.00 / No Goalies):** 2.3489
- **RMSE (Weight=0.40 / Current):** 2.3452
- **RMSE (OLS Fit w/ Intercept):** 2.3413