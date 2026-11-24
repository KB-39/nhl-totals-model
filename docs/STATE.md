# NHL TOTALS MODEL - STATE (v3.0 — Updated Nov 24, 2026)

- **PURPOSE:** Automated pregame NHL total-goals prediction & juice-aware market-line edge engine.
- **DATA SOURCES (All Free):**
  - NHL API (`nhl_api.py`): Schedule & UTC start times.
  - MoneyPuck (`dataset.py`, `goalies.py`): Game-by-game team stats (`all_teams.csv`) + multi-season goalie stats (`2022–2026 goalies.csv`).
  - Daily Faceoff (`dailyfaceoff.py`): Live starting goalie confirmations (`CONFIRMED` / `PROJECTED` / `UNKNOWN`, with scratch clearing).
  - ESPN Public API (`market_lines.py`): Consensus pregame Over/Under book lines (`5.5`, `6.0`, `6.5`) and `overOdds`/`underOdds` vig when available — strictly `state == 'pre'` only.

### MODEL ARCHITECTURE (v3.0 Champion)
- **Target:** `sportsbook_total_goals` (`actual_total_goals + 1.0` when `away_goals == home_goals` to account for the +1 shootout-winner goal).
- **Features (12 Dimensions, `features.py`):**
  - 5v5 Score-Venue Flurry-Adjusted xGF/xGA (`fxGF`, `fxGA`, `ewm(halflife=15)`)
  - Special Teams xGF/xGA (`All - 5v5`: `sp_fxGF`, `sp_fxGA`, `ewm(halflife=15)`)
  - 5v5 High-Danger xGF/xGA (`hdGF`, `hdGA`, `ewm(halflife=25)`)
  - All `shift(1)` Exponential Recency blended up to 50/50 with season-to-date expanding mean (with `post_ewm_*` carryover for season openers).
- **Core Regression (`model.py`, `project.py`):** Joint 12-feature `Ridge(alpha=10.0)` trained on 2021+, evaluated via strict expanding walk-forward (`2021..(s-1) -> s`) across 2024–2026 (`3,008` games, `reports/research_lab.md`):
  - **Walk-Forward Result:** Model RMSE **`2.3043`** (`+0.58%` improvement over trailing baseline, 95% CI **`[+0.27%, +0.87%]`**, Brier O5.5 **`0.24448`**, Brier U6.5 **`0.24603`**).
- **Goalie Layer (`goalies.py`, `project.py`):**
  - Zero hardcoded baselines. Sequential Empirical Bayes across real MoneyPuck `2022–2026` seasons starting from `0.00`, using data-derived year-over-year stabilization (`EB K = 9189.3 mins`) and accent/alias normalization (`normalize_goalie_name`).
  - Applied net-specifically using data-derived auxiliary `away_goals`/`home_goals` Ridge shares at `0.40x` transfer weight — ONLY when BOTH starters are `CONFIRMED` or `PROJECTED`.
- **Probability & Decision Rules (`project.py`):**
  - Empirical goal distribution exponentially tilted (`brentq`) to `fair_total_goalie`.
  - Priced straight market lines (`5.5`, `6.0`, `6.5`) only, verified goalies + live market line required: `abs(fair_total_goalie - book_line) >= 0.30` AND `prob >= max(0.555, break_even_prob + 0.03)` when ESPN vig is known (or `0.555` otherwise).
- **Forward Logger & UI (`forward_log.py`, `signals.py`):**
  - Clean v2/v3 record epoch starting **`2026-11-24`** (`0-0` start, Legacy v1 preserved in archive), plus head-to-head **Base xG vs. Goalie-Adjusted** RMSE/MAE/Brier tracker.
  - Pre-puck-drop lock (`now < start_time_utc`, `5:00 AM CT` slate rollover).

### TESTED & REJECTED (Do NOT Re-Test)
1. `away_b2b` / `home_b2b` binary flags in Ridge: Hurt holdout (`0.15%`, CI crossed zero).
2. Team-level rolling `GSAx` in Ridge: Hurt holdout (`0.28%`, CI crossed zero).
3. Unscaled `RidgeCV(alpha=100.0)` & `StandardScaler + RidgeCV(alpha=1467.8)`: Over-smoothed (`0.28%` / `0.34%`).
4. 5v5 `unblockedShotAttempts` Pace in Ridge: Added noise (`2.3098` vs `2.3097`).
5. Two independent 4-feature Bivariate Regressions: Lost cross-team dynamics (`CI [-0.03%, 0.90%]`).
6. Unpriced `ALT OVER 5.5` at `59.5%`: Negative EV against `-175` to `-200` alt juice.
7. Per-60 5v5 + clean `5on4`/`4on5` (`+0.21%`) and Discipline/PP×PK (`+0.17%`): Both worse than `All - 5v5`, CI crossed zero (`research_lab.md`).
8. Matchup parity/interactions (`+0.32%`), damped finishing (`+0.33%`), Rebounds (`+0.49%`), Medium-Danger (`+0.57%` with extra params), and parametric Negative Binomial PMF (`0.24502` Brier vs `0.24448` empirical).
