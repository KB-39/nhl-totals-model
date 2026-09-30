# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** 0 (Snapshot Logger)
- **STATUS:** Active pipeline debugging
- **MODE:** PAPER
- **HOLDOUT SEASONS:** MISSING (Phase 1/2)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net, excluding shootout.

### DATA SOURCES
- **NHL API (Schedule):** GREEN. (Verified working).
- **Odds API (Totals):** GREEN. (Verified working. Monthly Budget = 500 Credits).
- **Daily Faceoff (Goalies):** YELLOW. (UNVERIFIED DOM schema, running advanced discovery scanner to capture Next.js payload).

### UNVALIDATED / EXPERIMENTAL
- Everything beyond simple data capture is UNVALIDATED.
- DFO scraping logic is EXPERIMENTAL fallback awaiting schema validation.

### NEXT STEP
Run the updated DFO discovery scanner and paste the resulting `reports/latest.md` report back to chat to lock in the final DFO schema.
