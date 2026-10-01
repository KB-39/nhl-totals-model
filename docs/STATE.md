# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** 3 (Goalie Model)
- **STATUS:** Ingesting historical goalie data
- **MODE:** PAPER
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net, excluding shootout.

### DATA SOURCES
- **NHL API:** GREEN. 
- **Odds API:** GREEN. 
- **Daily Faceoff:** GREEN.
- **MoneyPuck:** GREEN. 

### PHASE 2 RESULTS (Team 5v5 xG Base)
- **Result:** FAILED ACCEPTANCE TEST (1.54% RMSE Improvement vs 2.0% target).
- **Action:** Base 5v5 team metrics are insufficient alone. Transitioning to Phase 3 to layer Goalie GSAx.

### UNVALIDATED / EXPERIMENTAL
- The goalie feature parameters and shrinkage weights are currently UNVALIDATED.

### NEXT STEP
Run the Phase 3 goalie ingestion pipeline and paste the `reports/phase3_goalies.md` output to verify the column names and sample sizes.
