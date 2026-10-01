# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** 5 (Probability Distribution)
- **STATUS:** Testing Poisson vs Negative Binomial fit
- **MODE:** PAPER
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net, excluding shootout.

### PHASE 4 RESULTS (Ablation Complete)
- **Result:** FAILED ABLATION. (RMSE dropped to 1.45%).
- **Action:** Special Teams and B2B are discarded. The Phase 2 Base 5v5 features are permanently locked as the final projection model.

### NEXT STEP
Run Phase 5 Distribution Evaluation to find the lowest Negative Log-Likelihood (NLL) fit for our probability distributions.
