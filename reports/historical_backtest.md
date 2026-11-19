# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2970
**Overall Mean Absolute Error (MAE):** 1.855 goals
**Average actual total:** 6.113 | **Average fair_total:** 6.173

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.8%
- **Base rate Under 5.5:** 44.2%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 990 | 6.01 | 5.88 | 50.5 |
| Middle third | 990 | 6.18 | 6.18 | 57.6 |
| High third | 990 | 6.33 | 6.29 | 59.4 |

- **High third minus Low third (Over 5.5 hit %):** +8.9 points (95% bootstrap CI [+4.4, +13.0])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.3%
- **Base rate Under 6.5:** 57.7%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 990 | 6.01 | 5.88 | 37.4 |
| Middle third | 990 | 6.18 | 6.18 | 44.1 |
| High third | 990 | 6.33 | 6.29 | 45.4 |

- **High third minus Low third (Over 6.5 hit %):** +8.0 points (95% bootstrap CI [+3.5, +12.6])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.