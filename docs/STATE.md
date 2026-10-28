# docs/STATE.md
# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** PRODUCTION & RE-VALIDATION
- **STATUS:** Active Production (Audited V6 Gate, Strict Same-Book Matching)
- **MODE:** PAPER (Live Mode Blocked by Gate)
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (SPENT / RETROSPECTIVE BENCHMARK)
- **TARGET DEFINITION:** Regulation + overtime goals, including empty-net goals and the official shootout decider (+1 goal) to ensure exact parity with DraftKings/FanDuel sportsbook settlement.

### AUDIT V6 PROTOCOL
- **CLV Matching (`gate.py`):** Strictly same-book and same-line matching. First-signal entry evaluated relative to closing no-vig probability. Cross-book comparisons eliminated.
- **CLV Gate Decision Logic:**
  - `PASSED`: 95% CI lower bound > 0.0% (requires $\ge 30$ observations of active model version).
  - `FAILED`: 95% CI upper bound < 0.0%.
  - `INCONCLUSIVE`: 95% CI straddles zero.
  - `NOT_ESTABLISHED`: Active version sample < 30.
- **Timing Gate (`predict.py`):** Both goalies CONFIRMED required before authorizing bets (shields model from unpriced goalie news).
- **Execution (`predict.py`):** Hard-filtered in code to DraftKings and FanDuel only. 50/50 market shrinkage active. Minimum 2.5% edge. Kelly capped at 3.0%.

### NEXT STEP
Commit the updated `gate.py`, `predict.py`, and `docs/STATE.md`, run the Gate workflow, and inspect `reports/gate_report.md`.
