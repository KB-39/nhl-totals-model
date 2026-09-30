# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** 0 (Snapshot Logger)
- **STATUS:** Initializing Phase 0 pipeline
- **MODE:** PAPER
- **HOLDOUT SEASONS:** MISSING (Phase 1/2)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net, excluding shootout.

### DATA SOURCES
- **NHL API (Schedule):** GREEN
- **Odds API (Totals):** UNVERIFIED budget behavior, awaiting first live run to capture `x-requests-remaining`.
- **Daily Faceoff (Goalies):** UNVERIFIED DOM schema, logging HTML snippets for structural discovery.

### UNVALIDATED / EXPERIMENTAL
- Everything beyond simple data capture is UNVALIDATED.
- DFO scraping logic is EXPERIMENTAL fallback awaiting schema validation.

### NEXT STEP
Execute iPhone setup instructions to run the first Phase 0 GitHub Action and paste the resulting `reports/latest.md` report back to chat.
