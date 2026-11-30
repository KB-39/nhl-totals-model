# Live Logged Games Post-Mortem Audit

## 2. Live Skater Layer (43 v4.0 Games)
- **Empirical Skater Multiplier on `skater_delta` (`0.50x` logged):** **`-1.417 ± 2.576`** (intercept `-0.458`)
- **RMSE (+Goalies only):** 2.4211 | **RMSE (+Skaters):** 2.4344

## 3. Model vs. Market Line (81 Games w/ Book Line)
- **Model RMSE:** `2.5567` | **Market `book_line` RMSE:** `2.5148`
- **Avg Settled Total:** `6.407` | **Avg Model:** `6.411` | **Avg Book:** `6.253`

| Model Weight (`alpha * Model + (1-alpha) * Book`) | RMSE |
|---:|---:|
| 1.00 | 2.5567 |
| 0.75 | 2.5386 |
| 0.50 | 2.5255 |
| 0.35 | 2.5201 |
| 0.25 | 2.5175 |
| 0.00 | 2.5148 |

### Breakdown by Book Line
| Book Line | Games | Avg Actual | Avg Model | Over Hit % | Under Hit % |
|---:|---:|---:|---:|---:|---:|
| 5.5 | 20 | 6.00 | 6.29 | 55.0% | 45.0% |
| 6.5 | 61 | 6.54 | 6.45 | 49.2% | 50.8% |
