# docs/STATE.md
# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** PRODUCTION & DATA GATHERING
- **STATUS:** Active Production (v1.9.0 Logit-Shift Model Live)
- **MODE:** PAPER (Live Mode Blocked by Gate)
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net; settlement parity includes shootout decider.

### V1.9.0 PROBABILITY UPGRADE
- **The Fake Edge Trap Eliminated:** Model replaces Poisson PMF with a Logit-Space Shift. Predictions are anchored to the market's no-vig probability and shifted slightly using the 5v5 Fair Total signal ($\beta = 0.15$). 
- **Conservative Signal:** Eliminates artificial 10%+ edges caused by line fading. Expected output is near-zero edges (`PASS`) until empirical sample reaches 600 games to fit regression weights natively.
- **Predictor Timing:** Eliminates 1-game lag. Matches post-game features.

### NEXT STEP
Run Phase 7 Daily Predictor to generate the conservative v1.9.0 market-aligned predictions. Expect to see `PASS` on nearly all games until the 600-game threshold is reached.
