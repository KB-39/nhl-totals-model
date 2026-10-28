# docs/STATE.md
# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** POST-AUDIT HARDENING & PRODUCTION
- **STATUS:** Active production (Audited & Hardened)
- **MODE:** PAPER
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net; sportsbook settlement includes shootout-deciding goal for DraftKings/FanDuel parity.

### AUDIT REPAIR RECORD
- **CLV Engine (`gate.py`):** Repaired to enforce exact-line matching (`ticket_line == closing_line`) and pre-puck timestamp validation. True CLV: -4.19% (0.0 average line movement, reflecting pure retail juice).
- **Feature Pipeline (`features.py`):** Full-dataset mean imputation purged. Replaced with strictly trailing, expanding league averages (zero future leakage into early seasons).
- **State Building (`predict.py`):** Pre-game team states strictly filtered to completed games prior to the prediction date (`game_date < today`).
- **Execution Layer:** Multi-book line shopping active across DraftKings and FanDuel (`v1.6.0_LineShopping`).

### ACTIVE MODEL PARAMETERS
- **Features:** `away_proj_fxGF`, `home_proj_fxGF`, `away_proj_fxGA`, `home_proj_fxGA` (Flurry-Adjusted 5v5).
- **Algorithm:** Ridge Regression (alpha=1.0).
- **Distribution:** Poisson (closed-form PMF/CDF).
- **Stake Sizing:** Quarter-Kelly (0.25 multiplier).
- **Betting Gate:** Both goalies CONFIRMED, minimum 1% EV, PAPER mode enforced.

### NEXT STEP
Verify that the holdout performance remains solid without historical data leakage by inspecting `reports/phase4_evaluation.md`.
