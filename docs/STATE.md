# NHL TOTALS MODEL - STATE (Updated Nov 24, 2026)

- **PURPOSE:** Automated pregame NHL total-goals prediction & juice-aware market-line edge engine.
- **DATA SOURCES (All Free):**
  - NHL API (`nhl_api.py`): Schedule & UTC start times.
  - MoneyPuck (`dataset.py`, `goalies.py`): Game-by-game team stats (`all_teams.csv`) + multi-season goalie stats (`2022–2026 goalies.csv`).
  - Daily Faceoff (`dailyfaceoff.py`): Live starting goalie confirmations (`CONFIRMED` / `PROJECTED` / `UNKNOWN`, with scratch clearing).
  - ESPN Public API (`market_lines.py`): Consensus pregame Over/Under book lines (`5.5`, `6.0`, `6.5`) and `overOdds`/`underOdds` vig when available — strictly `state == 'pre'` only.

### MODEL ARCHITECTURE (Current Champion)
- **Target:** `sportsbook_total_goals` (`actual_total_goals + 1.0` when `away_goals == home_goals` to account for the +1 shootout-winner goal).
- **Features (8 Dimensions, `features.py`):** 5v5 Score-Venue Flurry-Adjusted xGF/xGA + Special Teams xGF/xGA (`All - 5v5`), using `shift(1)` Exponential Recency (`ewm(halflife=15)`) blended up to 50/50 with season-to-date expanding mean (with `post_ewm_*` carryover for season openers).
- **Core Regression (`model.py`, `project.py`):** Joint 8-feature `Ridge(alpha=1.0)` trained on 2021+, evaluated via strict expanding walk-forward (`2021..(s-1) -> s`) across 2024–2026 (`3,008` games):
  - **Walk-Forward Result (`reports/model_evaluation.md`):** Model RMSE **`2.3080`** vs. Baseline **`2.3177`** (**`+0.42%` improvement**, 95% CI **`[0.17%, 0.65%]`**, `PASSED: True`). Outperformed `StandardScaler + RidgeCV(alpha=1467.8)` (`2.3098` / `+0.34%`).
- **Goalie Layer (`goalies.py`, `project.py`):**
  - Zero hardcoded goalie baselines. Sequential Empirical Bayes across real MoneyPuck `2022–2026` seasons starting from `0.00`, using data-derived year-over-year stabilization (`EB K = 9189.3 mins`) and accent/alias normalization (`normalize_goalie_name`).
  - Applied net-specifically using data-derived auxiliary `away_goals`/`home_goals` Ridge shares at **`0.40x`** transfer weight — ONLY when BOTH starters are `CONFIRMED` or `PROJECTED` (`UNKNOWN` = `0.00`).
- **Probability Engine & Calibration (`project.py`, `historical_backtest.py`):**
  - Empirical goal distribution exponentially tilted (`brentq`) to `fair_total_goalie`.
  - Walk-forward calibration (`reports/historical_backtest.md`, `3,008` games): beats base-rate Brier & Log Loss on both `Over 5.5` and `Under 6.5`; hit rates at `55.5%+` align within `~1–2%` (`Over 5.5` 60%+ bucket: `63.5%`; `Under 6.5` 60%+ bucket: `63.1%`).
- **Official Call Rules (`project.py`):**
  - Priced straight market lines (`5.5`, `6.0`, `6.5`) only, verified goalies + live market line required (no unpriced Alt lines).
  - `OVER` / `UNDER {book_line}`: `abs(fair_total_goalie - book_line) >= 0.30` AND `prob >= max(0.555, break_even_prob + 0.03)` when ESPN vig is available (or `0.555` otherwise).
- **Forward Logger & UI (`forward_log.py`, `signals.py`):**
  - Pre-puck-drop lock (`now < start_time_utc`, projections within 4 hours, `5:00 AM CT` slate rollover in `config.get_nhl_date()`).
  - Grades `OVER` / `UNDER` plays including `6.0` pushes (`W-L-P`), enforces `goalies_verified` on any historical inference, and outputs mobile-first dashboard to `README.md` and `reports/daily_signals.md`.
- **Automation & Tests (`.github/workflows/`, `tests/test_phase0.py`):**
  - `phase7_project.yml`: Runs `pytest`, `main.py`, `project.py`, `signals.py`, `forward_log.py`, and `export_handoff.py` during daytime + 15-min prime-time evening crons (`22–03 UTC`, covering West Coast starts).
  - `phase2_pipeline.yml`: Daily `14:17 UTC` (`8:17 AM CT` CST / `9:17 AM CT` CDT) tests, dataset rebuild, walk-forward evaluation, backtest/calibration audit, forward grading, fresh today projections, and `README.md` refresh.
  - `phase0_collector.yml`: Manual `workflow_dispatch` only.

### TESTED & REJECTED (Do NOT Re-Test)
1. `away_b2b` / `home_b2b` binary flags in Ridge: Hurt holdout (`0.15%`, CI crossed zero).
2. Team-level rolling `GSAx` in Ridge: Hurt holdout (`0.28%`, CI crossed zero).
3. Unscaled `RidgeCV` (`alpha=100.0`) & `StandardScaler + RidgeCV(alpha=1467.8)` via TimeSeriesSplit: Over-smoothed (`0.28%` / `0.34%` < `0.42%`).
4. 5v5 `unblockedShotAttempts` Pace in Ridge: Added noise (`2.3098` vs `2.3097`).
5. Splitting into two independent 4-feature Bivariate Regressions: Lost cross-team possession dynamics (`CI [-0.03%, 0.90%]`, `PASSED: False`).
6. Unpriced `ALT OVER 5.5` at `59.5%`: Negative EV against typical `-175` to `-200` alt juice without market pricing.
