# NHL Totals R&D Lab — Strict Walk-Forward 2024-2026

- **MoneyPuck Columns Detected:** `iceTime=True`, `penalties=True`, `highDanger=True`
- **Holdout Games Evaluated:** 3008

| Experiment | RMSE | Imp % | 95% Boot CI | Brier O5.5 | Brier U6.5 |
|:---|---:|---:|:---:|---:|---:|
| 0. Current Champion (8-feat Ridge a=1) | 2.3077 | +0.43% | [+0.17%, +0.68%] | 0.24511 | 0.24665 |
| A1. Per-60 5v5 + Clean 5on4/4on5 (a=1) | 2.3128 | +0.21% | [-0.04%, +0.43%] | 0.24573 | 0.24725 |
| A2. Per-60 5v5 + Clean 5on4/4on5 (a=10) | 2.3130 | +0.20% | [-0.04%, +0.42%] | 0.24577 | 0.24728 |
| B1. Clean Per-60 + Discipline/PPxPK (a=10) | 2.3138 | +0.17% | [-0.09%, +0.41%] | 0.24592 | 0.24743 |
| B2. Clean Per-60 + Discipline/PPxPK (a=25) | 2.3143 | +0.15% | [-0.11%, +0.39%] | 0.24602 | 0.24749 |
| C. Champion + High-Danger 5v5 xG (a=5) | 2.3045 | +0.57% | [+0.23%, +0.89%] | 0.24449 | 0.24605 |
| D. Champion + Parity & Interaction (a=5) | 2.3103 | +0.32% | [+0.06%, +0.56%] | 0.24552 | 0.24703 |
| E. Champion + Damped Finishing (a=5) | 2.3101 | +0.33% | [+0.01%, +0.62%] | 0.24529 | 0.24667 |
| F. Hybrid: Champ + PPxPK + Parity (a=10) | 2.3096 | +0.35% | [+0.10%, +0.59%] | 0.24526 | 0.24679 |
