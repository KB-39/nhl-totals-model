# docs/STATE.md
# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** PRODUCTION & MONITORING
- **STATUS:** Active Production (Audited V4, All CI Tests Green)
- **MODE:** PAPER (Live Mode Blocked by Gate)
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net; settlement parity includes shootout decider for DraftKings/FanDuel.

### TEST & AUDIT SUITE STATUS
- **CI Test Suite:** GREEN (All unit and regression tests passing).
- **Temporal Invariance (`tests/test_temporal.py`):** Verified. Modifying future data points causes 0% change in past features.
- **CLV Engine (`gate.py`):** Audited V4 fail-closed engine active. 68/74 qualified, exact line-matched, pre-puck verified.
- **Execution Layer (`predict.py`):** Multi-book line shopping active across DraftKings and FanDuel (`v1.6.0_LineShopping` with `[DK]` / `[FD]` tags).
- **Dashboard Layer:** Google Apps Script syncing `DAILY_SLATE`, `BETTING`, `RESULTS`, `SUMMARY`, and `ACTION` tabs.

### NEXT STEP
Run Phase 7 Daily Predictor to generate today's predictions using the audited pipeline.
