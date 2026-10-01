# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** 4 (Special Teams & Situational)
- **STATUS:** Testing PP xGF and Back-to-Back effects
- **MODE:** PAPER
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net, excluding shootout.

### PHASE 3 RESULTS (Goalie Model)
- **Result:** FAILED ABLATION.
- **Action:** GSAx coefficients were correctly negative, but RMSE improvement dropped to 1.53%. Trailing team-level goaltending is dropped from the base model per Section 9. 

### NEXT STEP
Run Phase 4 evaluation pipeline to test if Special Teams and Rest variables provide the required 2.0% out-of-sample edge.
