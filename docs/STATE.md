# docs/STATE.md
# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** PRODUCTION & MONITORING
- **STATUS:** Active Production (Fully Audited, Zero-Leakage Verified)
- **MODE:** PAPER
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net; sportsbook settlement includes shootout-deciding goal for DraftKings/FanDuel parity.

### VERIFIED BENCHMARKS (POST-AUDIT)
- **Feature Pipeline (`features.py`):** Strictly trailing expanding league averages (0% future dataset leakage).
- **Out-of-Sample Holdout (2024–2026):** Baseline RMSE 2.3469 $\rightarrow$ Model RMSE 2.3092 (**1.60% improvement**, 95% CI: `[1.05%, 2.13%]`). Status: PASSED.
- **Model Parameters (Ridge alpha=1.0):**
  - `away_proj_fxGF`: 0.5583
  - `home_proj_fxGF`: 0.4221
  - `away_proj_fxGA`: 0.7125
  - `home_proj_fxGA`: 0.5598
  - `intercept`: 1.6286
- **CLV Engine (`gate.py`):** Exact-line pre-puck matching verified. Average True CLV: -4.19% (0.0 average line shift).
- **Execution Layer (`predict.py`):** Multi-book line shopping active across DraftKings and FanDuel (`v1.6.0_LineShopping` with `[DK]` / `[FD]` visual tags).

### NEXT STEP
Commit `docs/STATE.md` to GitHub and check your Google Sheets `ACTION` tab before tonight's puck drops to review the live card.
