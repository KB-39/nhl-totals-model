# NHL TOTALS MODEL - STATE (v4.2 Dual-Track — Updated Dec 3, 2026)

- **PURPOSE:** Automated pregame NHL total-goals prediction, market-calibrated ESPN edge engine, & Polymarket/Kalshi Taker execution tracker.
- **DATA SOURCES (All Free):**
  - NHL API (`nhl_api.py`), MoneyPuck (`dataset.py`, `goalies.py`, `skaters.py`), Daily Faceoff (`dailyfaceoff.py`), ESPN Public API (`market_lines.py`, `skaters.py`), Polymarket & Kalshi Public APIs (`prediction_markets.py`).

### MODEL ARCHITECTURE (v4.2 Dual-Track)
- **Core Regression (`model.py`, `project.py`):** Joint 12-feature `Ridge(alpha=10.0)` trained on `2021+` `sportsbook_total_goals` (`3,008`-game walk-forward RMSE **`2.3047`**, `+0.56%`, 95% CI `[+0.26%, +0.85%]`).
- **Goalies (`goalies.py`, `project.py`):** Sequential Empirical Bayes (`2022–2026`, pinned `K = 9189.3m`) at **`1.00x`** transfer weight (verified across 75+ live games).
- **Star-Only Skaters (`skaters.py`, `project.py`):** `TOI >= 17.5m/gp`, `gp >= 3`, `K = 1500.0m`, **`1.00x`** transfer weight (`333`-game 2026 RMSE `2.3175 -> 2.2987`; recent `110`-game `2.5196 -> 2.4988`).
- **Dual Decision & Logging Tracks (`project.py`, `forward_log.py`, `exchange_log.py`):**
  - **Sportsbook (ESPN):** `85/15` Market Blend, `T-90m` lock, `goalies_verified`, `>= 0.30` edge, `>= max(55.5%, BE + 4%)`, graded in `predictions_log.csv` / `graded_predictions.csv`.
  - **Exchange (Poly / Kalshi):** `85/15` Blend vs exchange mid, `T-90m` lock, `goalies_verified`, spread `<= 3c`, Poly liquidity `>= $2,500`, cost in `[0.20, 0.85]`, **max 1 best line per game** with `Take Edge >= +4.0c` (after Kalshi `0.07*P*(1-P)` taker fee), logged in `exchange_log.csv` and graded on `Risk-1u` units (`(1 - cost)/cost` on win, `-1.00u` on loss).
- **Automation (`cron-job.org`):** `phase7_project.yml` every 15m (`10:08 AM–9:53 PM CT`) + `phase2_pipeline.yml` daily at `10:02 AM CT`, serialized under `data-writers`.
