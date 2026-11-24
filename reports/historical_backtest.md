# Historical Backtest & Calibration Audit (2024-2026 Walk-Forward)

**Total Games Scored:** 3008
**Target:** `sportsbook_total_goals`
**Overall Mean Absolute Error (MAE):** 1.863 goals
**Average settled total:** 6.195 | **Average fair_total:** 6.216

## Threshold: 5.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 5.5:** 56.0%
- **Base rate Under 5.5:** 44.0%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 1003 | 6.04 | 6.00 | 52.3 |
| Middle third | 1002 | 6.22 | 6.22 | 55.2 |
| High third | 1003 | 6.39 | 6.37 | 60.5 |

- **High third minus Low third (Over 5.5 hit %):** +8.2 points (95% bootstrap CI [+3.8, +12.5])

## Threshold: 6.5 Goals (Sportsbook Settlement)

- **Base rate (all games) Over 6.5:** 45.1%
- **Base rate Under 6.5:** 54.9%

| Model fair_total group | Games | Avg fair_total | Avg settled total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 1003 | 6.04 | 6.00 | 41.5 |
| Middle third | 1002 | 6.22 | 6.22 | 45.8 |
| High third | 1003 | 6.39 | 6.37 | 48.2 |

- **High third minus Low third (Over 6.5 hit %):** +6.7 points (95% bootstrap CI [+2.4, +11.1])

## Probability Calibration: Over 5.5

- **Model Brier:** 0.24514 vs **Base Rate Brier:** 0.24638 (diff: -0.00124)
- **Model Log Loss:** 0.68336 vs **Base Rate Log Loss:** 0.68589 (diff: -0.00253)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 21 | 49.3% | 33.3% | -16.0% |
| 50.0-52.5% | 175 | 51.6% | 56.0% | +4.4% |
| 52.5-55.5% | 741 | 54.3% | 52.4% | -1.9% |
| 55.5-58.0% | 1053 | 56.8% | 55.0% | -1.8% |
| 58.0-60.0% | 662 | 58.9% | 58.5% | -0.4% |
| 60.0%+ | 356 | 61.2% | 63.5% | +2.3% |

## Probability Calibration: Under 6.5

- **Model Brier:** 0.24672 vs **Base Rate Brier:** 0.24764 (diff: -0.00092)
- **Model Log Loss:** 0.68656 vs **Base Rate Log Loss:** 0.68843 (diff: -0.00187)

| Model Prob Bucket | Games | Avg Pred % | Actual Hit % | Gap (Act - Pred) |
|---|---:|---:|---:|---:|
| <50.0% | 177 | 48.9% | 45.8% | -3.1% |
| 50.0-52.5% | 637 | 51.4% | 52.6% | +1.2% |
| 52.5-55.5% | 1212 | 54.0% | 54.6% | +0.6% |
| 55.5-58.0% | 706 | 56.6% | 57.6% | +1.0% |
| 58.0-60.0% | 211 | 58.9% | 58.8% | -0.1% |
| 60.0%+ | 65 | 60.9% | 63.1% | +2.1% |

## Empirical Goalie Transfer Audit (2026 Out-of-Sample)

- **Pre-2026 EB Stabilization Constant:** `K = 9189.3` mins
- **Verified 2026 Games Analyzed:** 265
- **Empirical Transfer Weight (Slope on -net_GSAx):** **-0.487 ± 0.881**
- **RMSE (Weight=0.00 / No Goalies):** 2.3241
- **RMSE (Weight=0.40 / Current):** 2.3272
- **RMSE (Weight=-0.487 / Empirical Fit):** 2.3228