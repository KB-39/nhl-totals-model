# docs/STATE.md
# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** PRODUCTION & AUDITED GATING
- **STATUS:** Active Production (Audited V4 Gating, Fail-Closed)
- **MODE:** PAPER (Live Mode Blocked by Gate)
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net; settlement parity includes shootout decider for DraftKings/FanDuel.

### AUDIT V4 VERIFICATION RECORD
- **CLV Engine (`gate.py`):** 68/74 qualified, 6 rejected for stale age (>120m). Average True CLV: -4.17% (95% CI: `[-4.40%, -3.89%]`). Average line shift: 0.0 goals. Gate Status: FAILED (Live Mode Blocked).
- **Temporal Integrity (`features.py`):** Zero future leakage. Expanding league mean anchored on strictly forward trailing observations (`test_temporal_leakage_invariance` passing).
- **Predictor State (`predict.py`):** Explicit pregame state cutoffs (`game_date < today`, completed games only).
- **Execution:** Dual-book line shopping active across DraftKings and FanDuel (`v1.6.0_LineShopping`).

### REPAIR CHECKLIST
- [x] Fail-closed control flow in `gate.py`
- [x] Pre-puck closing snapshot age enforcement (`CLOSING_WINDOW_MINUTES = 120`)
- [x] Exact line matching in CLV calculation
- [x] Removal of `.bfill()` future leakage in `features.py`
- [x] Regression test for temporal invariance (`tests/test_temporal.py`)
- [x] Root import configuration (`pytest.ini`)

### NEXT STEP
Run automated unit tests in GitHub Actions to verify test collection across all modules.
