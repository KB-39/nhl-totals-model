# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2956
**Overall Mean Absolute Error (MAE):** 1.853 goals
**Average actual total:** 6.11 | **Average fair_total:** 6.154

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.8%
- **Base rate Under 5.5:** 44.2%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 986 | 5.99 | 5.88 | 51.0 |
| Middle third | 985 | 6.15 | 6.16 | 56.2 |
| High third | 985 | 6.32 | 6.28 | 60.1 |

- **High third minus Low third (Over 5.5 hit %):** +9.1 points (95% bootstrap CI [+4.6, +13.4])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.2%
- **Base rate Under 6.5:** 57.8%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 986 | 5.99 | 5.88 | 37.6 |
| Middle third | 985 | 6.15 | 6.16 | 43.9 |
| High third | 985 | 6.32 | 6.28 | 45.2 |

- **High third minus Low third (Over 6.5 hit %):** +7.6 points (95% bootstrap CI [+3.1, +11.8])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.