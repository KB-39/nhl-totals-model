# docs/STATE.md
# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** PRODUCTION & MONITORING
- **STATUS:** Active Production (Audited V5 Engine, Fail-Closed)
- **MODE:** PAPER (Live Mode Blocked by Gate)
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net; settlement parity includes shootout decider for DraftKings/FanDuel.

### AUDIT V5 METRICS
- **True No-Vig CLV (`gate.py`):** +0.12% (68 qualifying first signals, 95% CI: `[-0.19%, 0.43%]`). Status: FAILED (Blocked by pre-registered rule).
- **Line Movement:** Average total shift: +0.007 goals.
- **Model Baseline (`model.py`):** Strictly trailing prior-season scoring baseline ($S-1$).
- **Features (`features.py`):** Strictly forward expanding league means (0% lookahead / no `.bfill()`).
- **Predictor (`predict.py`):** Pre-game completed-game state resolution (`v1.7.0_Audited`).

### NEXT STEP
Run Phase 2 Pipeline in GitHub Actions to evaluate the model against the honest prior-season baseline and inspect `reports/phase4_evaluation.md`.
