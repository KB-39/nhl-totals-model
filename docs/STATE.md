# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** ALL PHASES COMPLETE
- **STATUS:** PRODUCTION (Fully Autonomous)
- **MODE:** PAPER
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net, excluding shootout.

### SYSTEM ARCHITECTURE
- **Phase 0:** Automated Cron Jobs capture immutable snapshots of odds and goalies to prevent look-ahead bias.
- **Phase 1-2:** Cleaned 21,000+ historical games and built a strict, temporally-sound rolling 5v5 expected goals baseline.
- **Phase 3-4:** Ablation testing successfully protected the model from overfitting, discarding goaltending and special teams when they failed out-of-sample validation.
- **Phase 5:** Math engine verified that NHL totals follow a Poisson distribution.
- **Phase 6:** Vig-removal, fractional Kelly, and Expected Value (EV) math fully verified via unit tests.
- **Phase 7:** Predictor runs daily, merging live data with historical coefficients to generate no-vig probabilities.
- **Phase 8:** Apps Script seamlessly syncs the private repository data to the Google Sheets dashboard.

### MAINTENANCE
- The system runs itself. GitHub Actions will update the data every few hours.
- Open the Google Sheet daily to view the slate.
- The model remains in `PAPER` mode until sufficient live tracking proves profitability over the closing line.
