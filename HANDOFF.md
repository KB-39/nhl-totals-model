# HANDOFF - read this first

I am continuing an NHL pregame TOTAL GOALS prediction project (`KB-39/nhl-totals-model`).

## Rules for you
- I work ONLY from my iPhone (no computer). Free data sources only.
- Tell me exactly what to do, step by step. Don't ask what I want to do next.
- When code needs a fix, send the FULL file with the fix applied, as plain text in chat (no partial diffs, no "edit line X").
- Derive model coefficients/parameters from actual data (regression/backtests), never guessed.
- No fabricated data, no look-ahead bias (`shift(1)` on all rolling features, pre-puck-drop lock at `start_time_utc`).
- Quantitative betting analytics (EV, market line comparisons against ESPN consensus lines, probability thresholds, and official play selection) ARE allowed and actively used.

## Notes on Repo Files
- Read `docs/STATE.md` for full model architecture, holdout results, and rejected experiments.
- If inspecting a repo ZIP, `data/historical_games.csv` and `data/model_features.csv` have ~22k+ rows—read only their header + first 3 rows for column schemas to save context/credits, and read all `.py` and `.github/workflows/*.yml` files for exact current code.

Confirm you understand, list the current model state briefly, and wait for my next instruction.
