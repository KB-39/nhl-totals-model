# docs/STATE.md
# NHL TOTALS QUANT MODEL - STATE

- **CURRENT PHASE:** PRODUCTION & DATA GATHERING
- **STATUS:** Active (v1.9.0 Logit-Shift, pure-market mode)
- **MODE:** PAPER (Live Mode Blocked by Gate)
- **HOLDOUT SEASONS:** 2024-2025 and 2025-2026 (treated as spent; judge only on forward data)
- **TARGET DEFINITION:** Regular-season total goals including OT, empty-net goals and the shootout winner's goal (matches FanDuel/Action Network settlement; verify DraftKings).

### v1.9.0 PROBABILITY LAYER
- Probabilities start from the market's no-vig conditional probability and are shifted in logit space by beta * (fair_total - line).
- `LOGIT_BETA = 0.0` in predict.py (pure market). No bets fire by design.
- beta may be changed only when reports/market_benchmark.md shows >= 600 closing-line games AND the incremental-signal 95% CI lower bound is above 0.

### FINDINGS TO KEEP IN MIND
- The model's own signal beyond the line has an SD of about 0.13 goals. Detecting a small true beta needs thousands of games.
- Closing line RMSE (2.180) beats the raw model (2.205) on the same 175 games.
- A bet needs roughly a 0.15 logit shift, so a weak signal essentially never produces one.

### NEXT STEPS
1. Check whether the Odds API plan includes the historical odds endpoint; if so, backfill historical closing totals and fit beta on thousands of games.
2. Test candidate features (goalie, special teams, rest/back-to-back, score-adjusted xG) by their incremental beta vs closing lines.
3. Stay in paper mode until an incremental beta is established.
