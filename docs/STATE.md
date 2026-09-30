# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** 1 (Historical Ingestion & Audit)
- **STATUS:** Running initial historical schema discovery
- **MODE:** PAPER
- **HOLDOUT SEASONS:** MISSING (Phase 1/2)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net, excluding shootout.

### DATA SOURCES
- **NHL API (Schedule):** GREEN. 
- **Odds API (Totals):** GREEN. (Budget constraint confirmed at 500/month).
- **Daily Faceoff (Goalies):** GREEN. 

### UNVALIDATED / EXPERIMENTAL
- Everything beyond Phase 0 raw data capture is UNVALIDATED.
- Historical data schema and completeness are currently UNVERIFIED.

### NEXT STEP
Run the `Phase 1 Audit` GitHub Action and paste `reports/audit_report.md` back to chat to define the scope of our historical validation dataset.
