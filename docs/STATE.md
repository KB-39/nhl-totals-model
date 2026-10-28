# docs/STATE.md
# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** PRODUCTION & MONITORING
- **STATUS:** Active Production (Audited V5.1, Modern-Era Trained, Market-Shrunk)
- **MODE:** PAPER (Live Mode Blocked by Gate)
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net; settlement parity includes shootout decider for DraftKings/FanDuel.

### AUDIT V5.1 VERIFICATIONS
- **Modern-Era Retraining (`model.py`):** Trained on `[2021, 2022, 2023]`. Baseline RMSE 2.3156 $\rightarrow$ Model RMSE 2.3081 (+0.32% improvement, 95% CI: `[0.09%, 0.55%]`). Status: PASSED (CI excludes zero).
- **Market Shrinkage (`predict.py`):** Active. Fair total is blended 50/50 with market line to eliminate flat-model variance trap.
- **Filter Thresholds:** `MIN_EDGE = 0.025` (2.5%), max Kelly stake capped at 3.0%.
- **Goalie Gate Paradox Resolved:** Goalies logged for audit trail, but bets are no longer blocked by goalie announcements.

### NEXT STEP
Run Phase 7 Daily Predictor in GitHub Actions and refresh Google Sheets to inspect the market-shrunk betting card.
