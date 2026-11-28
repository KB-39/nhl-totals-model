# NHL TOTALS MODEL - STATE (v4.0 — Updated Nov 28, 2026)

- **PURPOSE:** Automated pregame NHL total-goals prediction & juice-aware market-line edge engine.
- **DATA SOURCES (All Free):**
  - NHL API (`nhl_api.py`): Schedule & UTC start times.
  - MoneyPuck (`dataset.py`, `goalies.py`, `skaters.py`): Game-by-game team stats (`all_teams.csv`), multi-season goalies (`2022–2026 goalies.csv`), and multi-season skaters (`2023–2026 skaters.csv`).
  - Daily Faceoff (`dailyfaceoff.py`): Live starting goalie confirmations (`CONFIRMED` / `PROJECTED` / `UNKNOWN`, with scratch clearing).
  - ESPN Public API (`market_lines.py`, `skaters.py`): Pregame Over/Under median across all available ESPN books (`MIN_CONSENSUS_BOOKS=1`, `5.5` / `6.0` / `6.5`, line-matched `overOdds`/`underOdds` vig), and active NHL injuries (`Out` / `Injured Reserve` / `Suspension`).

### MODEL ARCHITECTURE (v4.0 Champion)
- **Target:** `sportsbook_total_goals` (`actual_total_goals + 1.0` when `away_goals == home_goals` to account for the +1 shootout-winner goal).
- **Features (12 Dimensions, `features.py` & `dataset.py`):**
  - 5v5 Score-Venue Flurry-Adjusted xGF/xGA (`flurryScoreVenueAdjustedxGoalsFor/Against`: `fxGF`, `fxGA`, `ewm(halflife=15)`).
  - Special Teams xGF/xGA (`All - 5v5` using Flurry-Adjusted `flurryAdjustedxGoalsFor/Against`: `sp_fxGF`, `sp_fxGA`, `ewm(halflife=15)` — intentionally flurry-only because `All` includes empty-net/extra-attacker situations).
  - 5v5 High-Danger xGF/xGA (`highDangerxGoalsFor/Against`: `hdGF`, `hdGA`, `ewm(halflife=25)`).
  - Hard schema guards in `dataset.py` fail loudly rather than substituting duplicate columns.
  - All `shift(1)` Exponential Recency blended up to 50/50 with season-to-date expanding mean (with `post_ewm_*` carryover for season openers).
- **Core Regression (`model.py`, `project.py`):** Joint 12-feature `Ridge(alpha=10.0)` trained on 2021+, evaluated via strict expanding walk-forward (`2021..(s-1) -> s`) across 2024–2026 (`3,008` games):
  - **Walk-Forward Result:** Model RMSE **`2.3047`** (`+0.56%` improvement over trailing baseline, 95% CI **`[+0.26%, +0.85%]`**, corr `0.0958`, `PASSED: True`).
- **Goalie Layer (`goalies.py`, `project.py`):**
  - Zero hardcoded baselines. Sequential Empirical Bayes across `2022–2026` MoneyPuck seasons starting from `0.00` (`EB K = 9189.3 mins`, pinned in `data/goalie_k.json`), applied at `0.40x` transfer weight ONLY when BOTH starters are non-`UNKNOWN` `CONFIRMED` or `PROJECTED`. Unmatched starters logged to `data/goalie_misses.csv`.
- **Skater Injury Layer (`skaters.py`, `project.py`):**
  - Sequential Empirical Bayes on `2025–2026` skater `(OnIce - OffIce)` total xG/60 × TOI/game (`K_skater = 245.0 mins`, pinned in `data/skater_k.json`), explicit `KeyError` schema guard, and `candidate_names` first-name alias matching.
  - Applies ESPN definite absences (`Out`, `Injured Reserve`, `Suspension`; excludes `Day-To-Day`) weighted by `(gp / team_gp) * 0.5^(missed / 15)` at `0.50x` transfer weight; unmapped players logged to `data/skater_misses.csv`.
- **Probability, Decision & CLV Rules (`project.py`, `forward_log.py`):**
  - Empirical goal PMF exponentially tilted (`brentq`) to `fair_total_final`.
  - Priced straight market lines (`5.5`, `6.0`, `6.5`) only, verified goalies + live market line required: `abs(fair_total_final - book_line) >= 0.30` AND `prob >= max(0.555, break_even_prob + 0.03)`.
  - Clean record epoch starting **`2026-11-24`**, preserving `was_triggered` / `trigger_pick` / `trigger_prob` / `trigger_book_line` even if a later pregame snapshot reverts to `PASS`, with flat-1u ROI and zero legacy phantom pick fabrication.
- **Workflow Hardening:** Both `phase7_project.yml` and `phase2_pipeline.yml` run `pytest` first and exit non-zero on any `RED` step failure.

### TESTED & REJECTED (Do NOT Re-Test)
1. `away_b2b` / `home_b2b` binary flags, `3-in-4` schedule density, & rest mismatch (`+0.51%` < `+0.56%`).
2. Team-level rolling `GSAx` in Ridge (`0.28%`, CI crossed zero).
3. Unscaled `RidgeCV(alpha=100.0)` & 8-feat `StandardScaler + RidgeCV(alpha=1467.8)` (`0.28%` / `0.34%`).
4. 5v5 `unblockedShotAttempts` Pace (`2.3098` vs `2.3097`).
5. Two independent 4-feature Bivariate Regressions (`CI [-0.03%, 0.90%]`).
6. Unpriced `ALT OVER 5.5` at `59.5%` (negative EV against `-175` to `-200` alt juice).
7. Per-60 5v5 + clean `5on4`/`4on5` (`+0.21%`) and Discipline/PP×PK (`+0.17%`).
8. Matchup parity/interactions (`+0.32%`), damped finishing (`+0.33%`), Rebounds (`+0.49%`), Medium-Danger (`+0.57%`), Negative Binomial PMF, and Two-Stage Reg+OT + P(SO) (`2.3161` worse in 2026).
