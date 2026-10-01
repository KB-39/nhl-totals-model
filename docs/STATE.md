# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** 6 (Market Comparison & Betting Engine)
- **STATUS:** Building betting mathematics and unit tests
- **MODE:** PAPER
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net, excluding shootout.

### PHASE 5 RESULTS (Probability Distribution)
- **Result:** POISSON WINS.
- **Action:** Negative Binomial dispersion collapsed to near-zero. Poisson achieved lower NLL (2.2499) out-of-sample and is permanently locked.

### NEXT STEP
Run Phase 6 Betting Engine tests to prove out the American odds conversion, vig removal, EV, and Kelly criterion mathematics.
