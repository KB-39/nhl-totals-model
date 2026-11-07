# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2888
**Overall Mean Absolute Error (MAE):** 1.854 goals
**Average actual total:** 6.114 | **Average fair_total:** 6.151

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.8%
- **Base rate Under 5.5:** 44.2%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 963 | 5.99 | 5.91 | 51.5 |
| Middle third | 962 | 6.15 | 6.14 | 55.8 |
| High third | 963 | 6.32 | 6.29 | 60.1 |

- **High third minus Low third (Over 5.5 hit %):** +8.6 points (95% bootstrap CI [+4.5, +12.9])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.2%
- **Base rate Under 6.5:** 57.8%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 963 | 5.99 | 5.91 | 38.1 |
| Middle third | 962 | 6.15 | 6.14 | 43.5 |
| High third | 963 | 6.32 | 6.29 | 45.1 |

- **High third minus Low third (Over 6.5 hit %):** +7.0 points (95% bootstrap CI [+2.6, +11.3])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.