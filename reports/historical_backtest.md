# Historical Backtest (Holdout Seasons 2024-2026)

**Total Games Scored:** 2855
**Overall Mean Absolute Error (MAE):** 1.852 goals
**Average actual total:** 6.11 | **Average fair_total:** 6.15

## Threshold: 5.5 Goals

- **Base rate (all games) Over 5.5:** 55.8%
- **Base rate Under 5.5:** 44.2%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 5.5 hit % |
|---|---|---|---|---|
| Low third | 952 | 5.99 | 5.92 | 51.6 |
| Middle third | 951 | 6.15 | 6.13 | 55.5 |
| High third | 952 | 6.31 | 6.29 | 60.3 |

- **High third minus Low third (Over 5.5 hit %):** +8.7 points (95% bootstrap CI [+4.4, +13.2])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.

## Threshold: 6.5 Goals

- **Base rate (all games) Over 6.5:** 42.1%
- **Base rate Under 6.5:** 57.9%
- A model with no skill hits the base rate no matter which side it picks.

| Model fair_total group | Games | Avg fair_total | Avg actual total | Over 6.5 hit % |
|---|---|---|---|---|
| Low third | 952 | 5.99 | 5.92 | 38.1 |
| Middle third | 951 | 6.15 | 6.13 | 43.0 |
| High third | 952 | 6.31 | 6.29 | 45.3 |

- **High third minus Low third (Over 6.5 hit %):** +7.1 points (95% bootstrap CI [+2.8, +11.9])
- This gap is the model's real signal. A positive gap whose CI excludes 0 means it ranks games correctly.