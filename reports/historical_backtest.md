# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2982
**Overall Mean Absolute Error (MAE):** 1.863 goals
**Average actual total:** 6.113 | **Average fair_total:** 6.246

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.9%
- **Base rate Under 5.5:** 44.1%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 994 | 6.09 | 5.89 | 51.2 |
| Middle third | 994 | 6.25 | 6.16 | 56.4 |
| High third | 994 | 6.40 | 6.29 | 60.0 |

- **High third minus Low third (Over 5.5 hit %):** +8.8 points (95% bootstrap CI [+4.1, +13.0])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.3%
- **Base rate Under 6.5:** 57.7%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 994 | 6.09 | 5.89 | 37.6 |
| Middle third | 994 | 6.25 | 6.16 | 43.6 |
| High third | 994 | 6.40 | 6.29 | 45.6 |

- **High third minus Low third (Over 6.5 hit %):** +7.9 points (95% bootstrap CI [+3.4, +12.2])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.