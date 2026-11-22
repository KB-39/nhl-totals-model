# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2996
**Overall Mean Absolute Error (MAE):** 1.864 goals
**Average actual total:** 6.121 | **Average fair_total:** 6.246

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 56.0%
- **Base rate Under 5.5:** 44.0%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 999 | 6.09 | 5.90 | 51.5 |
| Middle third | 998 | 6.25 | 6.16 | 56.3 |
| High third | 999 | 6.40 | 6.31 | 60.3 |

- **High third minus Low third (Over 5.5 hit %):** +8.8 points (95% bootstrap CI [+4.4, +12.9])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.4%
- **Base rate Under 6.5:** 57.6%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 999 | 6.09 | 5.90 | 37.8 |
| Middle third | 998 | 6.25 | 6.16 | 43.5 |
| High third | 999 | 6.40 | 6.31 | 45.8 |

- **High third minus Low third (Over 6.5 hit %):** +8.0 points (95% bootstrap CI [+3.8, +12.2])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.