# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2870
**Overall Mean Absolute Error (MAE):** 1.852 goals
**Average actual total:** 6.112 | **Average fair_total:** 6.151

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.8%
- **Base rate Under 5.5:** 44.2%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 957 | 5.99 | 5.91 | 51.5 |
| Middle third | 956 | 6.15 | 6.14 | 55.6 |
| High third | 957 | 6.31 | 6.29 | 60.3 |

- **High third minus Low third (Over 5.5 hit %):** +8.8 points (95% bootstrap CI [+4.4, +13.2])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.1%
- **Base rate Under 6.5:** 57.9%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 957 | 5.99 | 5.91 | 38.0 |
| Middle third | 956 | 6.15 | 6.14 | 43.2 |
| High third | 957 | 6.31 | 6.29 | 45.1 |

- **High third minus Low third (Over 6.5 hit %):** +7.1 points (95% bootstrap CI [+2.7, +11.2])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.