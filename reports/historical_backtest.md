# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2970
**Overall Mean Absolute Error (MAE):** 1.866 goals
**Average actual total:** 6.113 | **Average fair_total:** 6.286

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.8%
- **Base rate Under 5.5:** 44.2%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 990 | 5.94 | 5.83 | 49.9 |
| Middle third | 990 | 6.31 | 6.17 | 57.2 |
| High third | 990 | 6.61 | 6.34 | 60.4 |

- **High third minus Low third (Over 5.5 hit %):** +10.5 points (95% bootstrap CI [+5.9, +14.7])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.3%
- **Base rate Under 6.5:** 57.7%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 990 | 5.94 | 5.83 | 37.5 |
| Middle third | 990 | 6.31 | 6.17 | 43.1 |
| High third | 990 | 6.61 | 6.34 | 46.3 |

- **High third minus Low third (Over 6.5 hit %):** +8.8 points (95% bootstrap CI [+4.2, +12.9])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.