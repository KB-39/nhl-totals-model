# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2970
**Overall Mean Absolute Error (MAE):** 1.864 goals
**Average actual total:** 6.113 | **Average fair_total:** 6.246

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.8%
- **Base rate Under 5.5:** 44.2%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 990 | 6.09 | 5.88 | 51.1 |
| Middle third | 990 | 6.25 | 6.16 | 56.5 |
| High third | 990 | 6.40 | 6.29 | 59.9 |

- **High third minus Low third (Over 5.5 hit %):** +8.8 points (95% bootstrap CI [+4.7, +12.7])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.3%
- **Base rate Under 6.5:** 57.7%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 990 | 6.09 | 5.88 | 37.6 |
| Middle third | 990 | 6.25 | 6.16 | 43.7 |
| High third | 990 | 6.40 | 6.29 | 45.6 |

- **High third minus Low third (Over 6.5 hit %):** +8.0 points (95% bootstrap CI [+3.8, +12.2])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.