# NHL TOTALS MODEL - STATE (v4.2 — Updated Dec 2, 2026)

- **PURPOSE:** Automated pregame NHL total-goals prediction, market-calibrated EV engine, & Polymarket/Kalshi order-book scanner.
- **DATA SOURCES (All Free):**
  - NHL API (`nhl_api.py`): Schedule & UTC start times.
  - MoneyPuck (`dataset.py`, `goalies.py`, `skaters.py`): Game-by-game team stats (`all_teams.csv`), multi-season goalies (`2022–2026 goalies.csv`), and multi-season skaters (`2025–2026 skaters.csv`).
  - Daily Faceoff (`dailyfaceoff.py`): Live starting goalie confirmations (`CONFIRMED` / `PROJECTED` / `UNKNOWN`, with scratch clearing).
  - ESPN Public API (`market_lines.py`, `skaters.py`): Pregame Over/Under median across available ESPN books (`MIN_CONSENSUS_BOOKS=1`, line-matched vig, rejects split empty-match medians), and active NHL injuries.
  - Polymarket & Kalshi Public APIs (`prediction_markets.py`): Live bid/ask order books on `4.5 / 5.5 / 6.5 / 7.5` totals (`gamma-api.polymarket.com` + `KXNHLTOTAL` on Kalshi).

### MODEL ARCHITECTURE (v4.2 Champion)
- **Target:** `sportsbook_total_goals` (`actual_total_goals + 1.0` when `away_goals == home_goals` for shootout winner).
- **Features (12 Dimensions, `features.py` & `dataset.py`):** 5v5 Score-Venue Flurry-Adjusted xGF/xGA (`halflife=15`), Special Teams `All - 5v5` (`halflife=15`), 5v5 High-Danger xGF/xGA (`halflife=25`), all `shift(1)`.
- **Core Regression (`model.py`, `project.py`):** Joint 12-feature `Ridge(alpha=10.0)` trained on `2021+`:
  - **Walk-Forward Result (`3,008` games, `2024–2026`):** Model RMSE **`2.3047`** (`+0.56%`, 95% CI **`[+0.26%, +0.85%]`**, `PASSED: True`).
- **Goalie Layer (`goalies.py`, `project.py`):** Sequential Empirical Bayes across `2022–2026` MoneyPuck (`EB K = 9189.3m`, pinned in `data/goalie_k.json`) at **`1.00x`** transfer weight (`75`-game live validation: `RMSE 2.6919 -> 2.6598`).
- **Star-Only Skater Injury Layer (`skaters.py`, `project.py`):**
  - Strictly filters to star skaters (`toi_pg >= 17.5` mins/game, `gp >= 3`, `STAR_STABILIZATION_MINS = 1500.0`, **`1.00x`** transfer weight), removing bottom-6 noise.
  - **2026 NHL Boxscore Backtest:** Full 333-game RMSE `2.3175 -> 2.2987` (`slope 1.578 ± 0.658`); recent 110-game RMSE `2.5196 -> 2.4988` (beat both `No Skaters` and `All Skaters K=245`).
- **Market-Prior Calibration, Decision Rules & Exchange Scanner (`project.py`, `prediction_markets.py`, `signals.py`):**
  - Straight probabilities tilted onto `0.85 * fair_total_final + 0.15 * book_line` (`43`-game Brier `0.26083 -> 0.25816`), `T-90m` official lock window, `>= 0.30` edge, `>= max(0.555, break_even + 0.04)`.
  - `💎 Prediction Markets` drawer compares `85/15` Model/Market Fair % against live Polymarket & Kalshi `bid/ask` across `4.5 / 5.5 / 6.5 / 7.5` (including Kalshi `0.07*P*(1-P)` taker fee).

### TESTED & REJECTED (Do NOT Re-Test)
1. `away_b2b` / `home_b2b`, `3-in-4` schedule density, & rest mismatch (`+0.51%` < `+0.56%`).
2. Team-level rolling `GSAx` in Ridge, unscaled `RidgeCV(100)`, `StandardScaler+RidgeCV(1467.8)`, 5v5 pace, bivariate splits, unpriced `ALT OVER 5.5`.
3. Per-60 `5on5`/`5on4`/`4on5`, Discipline/PP×PK, parity, finishing, rebounds, Negative Binomial PMF, Two-Stage `Reg+OT + P(SO)`.
4. `GOALIE_TRANSFER_WEIGHT = 0.40` (double-shrunk `K=9189m`).
5. Unfiltered All-Skater ESPN Injury Layer (`K=245m`, role-player noise hurt live RMSE `2.4344` vs `2.4211` and recent `2.5284` vs `2.5196`).
