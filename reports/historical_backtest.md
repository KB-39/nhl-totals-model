# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2949
**Overall Mean Absolute Error (MAE):** 1.854 goals
**Average actual total:** 6.111 | **Average fair_total:** 6.154

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.8%
- **Base rate Under 5.5:** 44.2%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 983 | 5.99 | 5.89 | 51.0 |
| Middle third | 983 | 6.15 | 6.17 | 56.4 |
| High third | 983 | 6.32 | 6.28 | 60.0 |

- **High third minus Low third (Over 5.5 hit %):** +9.1 points (95% bootstrap CI [+4.4, +13.3])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.2%
- **Base rate Under 6.5:** 57.8%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 983 | 5.99 | 5.89 | 37.6 |
| Middle third | 983 | 6.15 | 6.17 | 43.8 |
| High third | 983 | 6.32 | 6.28 | 45.2 |

- **High third minus Low third (Over 6.5 hit %):** +7.5 points (95% bootstrap CI [+3.2, +11.9])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.