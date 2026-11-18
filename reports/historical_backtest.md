# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2967
**Overall Mean Absolute Error (MAE):** 1.855 goals
**Average actual total:** 6.114 | **Average fair_total:** 6.154

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.9%
- **Base rate Under 5.5:** 44.1%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 989 | 5.99 | 5.89 | 51.1 |
| Middle third | 989 | 6.15 | 6.16 | 56.2 |
| High third | 989 | 6.32 | 6.30 | 60.4 |

- **High third minus Low third (Over 5.5 hit %):** +9.3 points (95% bootstrap CI [+4.9, +13.8])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.3%
- **Base rate Under 6.5:** 57.7%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 989 | 5.99 | 5.89 | 37.7 |
| Middle third | 989 | 6.15 | 6.16 | 43.9 |
| High third | 989 | 6.32 | 6.30 | 45.4 |

- **High third minus Low third (Over 6.5 hit %):** +7.7 points (95% bootstrap CI [+3.5, +12.1])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.