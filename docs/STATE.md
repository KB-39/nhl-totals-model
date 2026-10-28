# docs/STATE.md
# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** PRODUCTION & MONITORING
- **STATUS:** Active Production (v1.8.0 Shrunk-Market Model Live)
- **MODE:** PAPER (Live Mode Blocked by Gate)
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (LOCKED)
- **TARGET DEFINITION:** Regulation + OT goals, including empty-net; settlement parity includes shootout decider for DraftKings/FanDuel.

### ACTIVE PRODUCTION ENGINE (v1.8.0)
- **Model Specification:** 5v5 Flurry-Adjusted xG (`fxGF`, `fxGA`), modern-era trained (`season >= 2021`), Ridge $\alpha=1.0$.
- **Market Calibration:** 50/50 Bayesian shrinkage between model projection and candidate market line ($\text{Fair}_{\text{shrunk}} = 0.50 \cdot \text{Fair}_{\text{raw}} + 0.50 \cdot \text{Line}$).
- **Betting Gate:** Minimum 2.5% edge (`MIN_EDGE = 0.025`), quarter-Kelly sizing capped at 3.0% maximum bankroll stake.
- **Execution Layer:** Line shopping across DraftKings and FanDuel active (`[DK]` / `[FD]`).
- **Dashboard Layer:** Google Sheets `ACTION` tab operating as an automated, distraction-free daily bet slip.

### NEXT STEP
Monitor tonight's two authorized wagers (CGY @ EDM Under 6.5, TOR @ SEA Under 6.5) and verify automated settlement grading tomorrow morning.
