# docs/STATE.md
# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** MODEL RE-CALIBRATION & VALIDATION
- **STATUS:** Testing Modern-Era Training Window (2021–2023)
- **MODE:** PAPER (Live Mode Blocked by Gate)
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net; settlement parity includes shootout decider for DraftKings/FanDuel.

### AUDIT FINDINGS (ROUND 2)
- **16-Year Baseline De-Bunked:** Model vs. trailing prior-season mean scored only +0.28% (95% CI: `[-0.04%, 0.60%]`). Dead-puck era (2008-2020) dragged down model weights.
- **R&D Test Active:** Retraining Ridge regression exclusively on the modern 32-team era (`[2021, 2022, 2023]`).

### NEXT STEP
Run Phase 2 Pipeline in GitHub Actions to test if modern-era retraining produces statistically significant holdout improvement over the 2.3156 prior-season baseline.
