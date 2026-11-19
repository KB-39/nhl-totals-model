# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2970
**Overall Mean Absolute Error (MAE):** 1.858 goals
**Average actual total:** 6.113 | **Average fair_total:** 6.179

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.8%
- **Base rate Under 5.5:** 44.2%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 990 | 6.08 | 5.90 | 51.0 |
| Middle third | 990 | 6.18 | 6.13 | 55.6 |
| High third | 990 | 6.28 | 6.31 | 60.9 |

- **High third minus Low third (Over 5.5 hit %):** +9.9 points (95% bootstrap CI [+5.6, +13.8])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.3%
- **Base rate Under 6.5:** 57.7%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 990 | 6.08 | 5.90 | 37.8 |
| Middle third | 990 | 6.18 | 6.13 | 43.0 |
| High third | 990 | 6.28 | 6.31 | 46.1 |

- **High third minus Low third (Over 6.5 hit %):** +8.3 points (95% bootstrap CI [+3.8, +12.5])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.