# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2906
**Overall Mean Absolute Error (MAE):** 1.85 goals
**Average actual total:** 6.116 | **Average fair_total:** 6.152

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.9%
- **Base rate Under 5.5:** 44.1%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 969 | 5.99 | 5.90 | 51.3 |
| Middle third | 968 | 6.15 | 6.14 | 55.8 |
| High third | 969 | 6.32 | 6.31 | 60.7 |

- **High third minus Low third (Over 5.5 hit %):** +9.4 points (95% bootstrap CI [+4.9, +13.8])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.3%
- **Base rate Under 6.5:** 57.7%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 969 | 5.99 | 5.90 | 37.9 |
| Middle third | 968 | 6.15 | 6.14 | 43.4 |
| High third | 969 | 6.32 | 6.31 | 45.6 |

- **High third minus Low third (Over 6.5 hit %):** +7.7 points (95% bootstrap CI [+3.4, +11.9])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.