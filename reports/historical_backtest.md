# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2909
**Overall Mean Absolute Error (MAE):** 1.851 goals
**Average actual total:** 6.113 | **Average fair_total:** 6.152

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.9%
- **Base rate Under 5.5:** 44.1%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 970 | 5.99 | 5.90 | 51.2 |
| Middle third | 969 | 6.15 | 6.14 | 55.7 |
| High third | 970 | 6.32 | 6.30 | 60.6 |

- **High third minus Low third (Over 5.5 hit %):** +9.4 points (95% bootstrap CI [+4.7, +13.5])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.2%
- **Base rate Under 6.5:** 57.8%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 970 | 5.99 | 5.90 | 37.8 |
| Middle third | 969 | 6.15 | 6.14 | 43.3 |
| High third | 970 | 6.32 | 6.30 | 45.6 |

- **High third minus Low third (Over 6.5 hit %):** +7.7 points (95% bootstrap CI [+3.1, +12.2])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.