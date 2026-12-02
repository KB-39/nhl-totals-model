# Star-Only vs. All-Skaters Backtest (2026 NHL Boxscores)

- **Games Evaluated:** 333

## 1. Full 2026 Season Sample
| Spec | Avg |Delta| | Slope ± SE | RMSE (w=0.00) | RMSE (w=0.50) | RMSE (w=1.00) |
|:---|---:|:---:|---:|---:|---:|
| All (K=245, raw) | 0.4333 | 0.840 ± 0.268 | 2.3175 | 2.2983 | 2.3106 |
| Stars (TOI>=17.5, K=1500) | 0.1375 | 1.578 ± 0.658 | 2.3175 | 2.3057 | 2.2987 |
| Elite Only (TOI>=18.5, K=1500, |imp|>=0.08) | 0.1112 | 1.185 ± 0.718 | 2.3175 | 2.3101 | 2.3067 |

## 2. Recent Sample (>= 2026-11-15, 110 Games)
| Spec | RMSE (w=0.00) | RMSE (w=0.50) | RMSE (w=1.00) |
|:---|---:|---:|---:|
| All (K=245, raw) | 2.5196 | 2.5099 | 2.5284 |
| Stars (TOI>=17.5, K=1500) | 2.5196 | 2.5055 | 2.4988 |
| Elite Only (TOI>=18.5, K=1500, |imp|>=0.08) | 2.5196 | 2.5135 | 2.5137 |
