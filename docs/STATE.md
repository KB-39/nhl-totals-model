# NHL TOTALS MODEL - STATE (v4.1 — Updated Nov 30, 2026)

- **PURPOSE:** Automated pregame NHL total-goals prediction & market-calibrated EV engine.
- **DATA SOURCES (All Free):**
  - NHL API (`nhl_api.py`): Schedule & UTC start times.
  - MoneyPuck (`dataset.py`, `goalies.py`, `skaters.py`): Game-by-game team stats (`all_teams.csv`), multi-season goalies (`2022–2026 goalies.csv`), and multi-season skaters (`2023–2026 skaters.csv`).
  - Daily Faceoff (`dailyfaceoff.py`): Live starting goalie confirmations (`CONFIRMED` / `PROJECTED` / `UNKNOWN`, with scratch clearing).
  - ESPN Public API (`market_lines.py`, `skaters.py`): Pregame Over/Under median across available ESPN books (`MIN_CONSENSUS_BOOKS=1`, line-matched vig, rejects split empty-match medians), and active NHL injuries.

### MODEL ARCHITECTURE (v4.1 Champion)
- **Target:** `sportsbook_total_goals` (`actual_total_goals + 1.0` when `away_goals == home_goals` for shootout winner).
- **Features (12 Dimensions, `features.py` & `dataset.py`):**
  - 5v5 Score-Venue Flurry-Adjusted xGF/xGA (`ewm(halflife=15)`), Special Teams `All - 5v5` Flurry-Adjusted xGF/xGA (`ewm(halflife=15)`), and 5v5 High-Danger xGF/xGA (`ewm(halflife=25)`), all `shift(1)` blended up to 50/50 with season expanding mean.
- **Core Regression (`model.py`, `project.py`):** Joint 12-feature `Ridge(alpha=10.0)` trained on `2021+`:
  - **Walk-Forward Result (`3,008` games, `2024–2026`):** Model RMSE **`2.3047`** (`+0.56%`, 95% CI **`[+0.26%, +0.85%]`**, `PASSED: True`).
- **Goalie Layer (`goalies.py`, `project.py`):**
  - Sequential Empirical Bayes across `2022–2026` MoneyPuck seasons starting from `0.00` (`EB K = 9189.3 mins`, pinned in `data/goalie_k.json`), applied at **`1.00x`** transfer weight ONLY when both starters are non-`UNKNOWN` `CONFIRMED` or `PROJECTED`.
  - **Live Empirical Validation (`75` verified games):** `w = 1.00` improved RMSE **`2.6919 → 2.6598`** (beating double-shrunk `0.40x` at `2.6717`; empirical slope `1.233 ± 0.799`).
- **Skater Injury Layer (`skaters.py`, Shadow-Only):**
  - Tracked in `skater_delta`/`skater_notes` (`K_skater = 245.0m`) for monitoring, but set to **`0.00` active weight** after live 43-game evaluation showed it worsened all 4 accuracy metrics vs. `+ Goalies` (`RMSE 2.4344` vs `2.4211`; Brier higher across every market blend).
- **Market-Prior Calibration & Decision Rules (`project.py`, `forward_log.py`):**
  - Probabilities computed by tilting empirical goal PMF to `0.85 * fair_total_final + 0.15 * book_line` (improves live 43-game Brier vs. Book from `0.26083 → 0.25816`).
  - Official lock window: **`<= 90` minutes before `start_time_utc`** (`> 90m` previews as `⏰ Early Value` in `👀 On Deck`).
  - Official call gates: verified goalies + live line + `abs(fair_total_final - book_line) >= 0.30` AND `prob >= max(0.555, break_even_prob + 0.04)` (filters `-125`/`-135` `Over 5.5` traps; simulated `+41.3% ROI` across 43 live-odds games).
- **Automation (`cron-job.org` + `data-writers` concurrency):** `phase7_project.yml` every 15m (`10 AM–9 PM CT`) + `phase2_pipeline.yml` at `10:02 AM CT`.

### TESTED & REJECTED (Do NOT Re-Test)
1. `away_b2b` / `home_b2b`, `3-in-4` schedule density, & rest mismatch (`+0.51%` < `+0.56%`).
2. Team-level rolling `GSAx` in Ridge (`0.28%`), unscaled `RidgeCV(100)`, `StandardScaler+RidgeCV(1467.8)` (`0.34%`), 5v5 pace (`2.3098`), bivariate split regressions, unpriced `ALT OVER 5.5`.
3. Per-60 `5on5`/`5on4`/`4on5` (`+0.21%`), Discipline/PP×PK (`+0.17%`), parity (`+0.32%`), finishing (`+0.33%`), rebounds (`+0.49%`), Negative Binomial PMF, Two-Stage `Reg+OT + P(SO)`.
4. `GOALIE_TRANSFER_WEIGHT = 0.40` (double-shrunk `K=9189m`, worse RMSE than `1.00`).
5. Active `0.50x` ESPN Skater Injury weight (`K=245m` noisy role-player deltas hurt live RMSE & Brier across 43 games).
