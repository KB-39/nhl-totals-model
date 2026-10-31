# Feature screen vs closing line
- Closing source: odds_snapshots.csv (last pre-puck DK/FD quote)
- Games with line and outcome (pushes excluded): 204
- Walk-forward folds (ISO week): [('2026-W43', 48), ('2026-W44', 32)]
- Test games scored: 80 | market-only log-loss: 0.68996

| Feature set | Log-loss gain vs market (x1000) | 95% CI (x1000) | Verdict |
|---|---|---|---|
| xG model only | -15.68 | [-28.76, +3.94] | inconclusive |