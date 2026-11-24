# NHL TOTALS MODEL - STATE (Updated Nov 23, 2026)

- **PURPOSE:** Automated pregame NHL total-goals prediction & actionable market-line edge engine.
- **DATA SOURCES (All Free):**
  - NHL API (`nhl_api.py`): Schedule & UTC start times.
  - MoneyPuck (`dataset.py`, `goalies.py`): Game-by-game team stats (`all_teams.csv`) + season goalie stats (`goalies.csv`).
  - Daily Faceoff (`dailyfaceoff.py`): Live starting goalie confirmations (`CONFIRMED` / `PROJECTED` / `UNKNOWN`).
  - ESPN Public API (`market_lines.py`): Consensus pregame Over/Under book lines (`5.5`, `6.0`, `6.5`) — strictly `state == 'pre'` only.

### MODEL ARCHITECTURE (Current Champion)
- **Target:** `sportsbook_total_goals` (`actual_total_goals + 1.0` when `away_goals == home_goals` to account for the +1 shootout-winner goal).
- **Features (8 Dimensions, `features.py`):** 5v5 Score-Venue Flurry-Adjusted xGF/xGA + Special Teams xGF/xGA (`All - 5v5`), using Exponential Recency (`ewm(halflife=15)`) blended 50/50 with season-to-date expanding mean.
- **Core Regression (`model.py`, `project.py`):** Joint 8-feature `Ridge(alpha=1.0)` trained on 2021+, holdout evaluated on 2024–2026.
  - **Holdout Result:** Model RMSE **`2.3026`** vs. Baseline **`2.3127`** (**`+0.44%` improvement**, 95% CI **`[0.20%, 0.70%]`**, `PASSED: True`).
- **Goalie Layer (`goalies.py`, `project.py`):** Bayesian-stabilized 2025+2026 GSAx/60 (`STABILIZATION_MINS=1500.0`, clipped `±0.45`), applied net-specifically (home goalie suppresses away score share, away goalie suppresses home score share) at **`0.40x`** transfer weight—ONLY when BOTH starters are `CONFIRMED` or `PROJECTED` (`UNKNOWN` = `0.00`).
- **Probability Engine:** Empirical goal distribution exponentially tilted (`brentq`) to `fair_total_goalie`.
- **Official Call Rules (`project.py`):**
  - Straight `OVER 5.5`: `book <= 5.5`, `o55 >= 55.5%`, `edge >= 0.30`
  - Straight `UNDER 6.5`: `book >= 6.5`, `u65 >= 55.5%`, `edge >= 0.30`
  - `ALT OVER 5.5`: `book >= 6.5`, `o55 >= 59.5%`
- **Forward Logger & UI (`forward_log.py`, `signals.py`):** Pre-puck-drop lock (`now < start_time_utc`, allows pregame goalie/line updates before start). Grades ONLY official actionable plays (`Official Actionable Record`: **13–7 / 65.0%**, Tier 1 `60%+`: **7–3 / 70.0%** across 147 graded games in DB). Outputs mobile-first dashboard to `README.md` and `reports/daily_signals.md`.
- **Automation (`.github/workflows/`):**
  - `phase7_project.yml`: Off-peak 15-min evening crons (`:08, :22, :38, :52`) running `main.py` -> `project.py` -> `signals.py` -> `forward_log.py`.
  - `phase2_pipeline.yml`: Daily `8:17 AM CT` (`17 14 * * *`) full dataset rebuild, evaluation, scoring, and `README.md` refresh.

### TESTED & REJECTED (Do NOT Re-Test)
1. `away_b2b` / `home_b2b` binary flags in Ridge: Hurt holdout (`0.15%`, CI crossed zero).
2. Team-level rolling `GSAx` in Ridge: Hurt holdout (`0.28%`, CI crossed zero).
3. `RidgeCV` (`alpha=100.0`) via TimeSeriesSplit: Over-smoothed (`0.28% < 0.34%`).
4. 5v5 `unblockedShotAttempts` Pace in Ridge: Added noise (`2.3098` vs `2.3097`).
5. Splitting into two independent 4-feature Bivariate Regressions: Lost cross-team possession dynamics (`CI [-0.03%, 0.90%]`, `PASSED: False`).
