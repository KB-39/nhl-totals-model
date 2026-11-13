# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2933
**Overall Mean Absolute Error (MAE):** 1.852 goals
**Average actual total:** 6.112 | **Average fair_total:** 6.153

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.8%
- **Base rate Under 5.5:** 44.2%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 978 | 5.99 | 5.90 | 51.1 |
| Middle third | 977 | 6.15 | 6.16 | 56.2 |
| High third | 978 | 6.32 | 6.28 | 60.1 |

- **High third minus Low third (Over 5.5 hit %):** +9.0 points (95% bootstrap CI [+4.6, +13.3])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.2%
- **Base rate Under 6.5:** 57.8%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 978 | 5.99 | 5.90 | 37.7 |
| Middle third | 977 | 6.15 | 6.16 | 43.8 |
| High third | 978 | 6.32 | 6.28 | 45.2 |

- **High third minus Low third (Over 6.5 hit %):** +7.5 points (95% bootstrap CI [+3.5, +11.5])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.