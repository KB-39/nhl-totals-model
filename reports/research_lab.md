# Live 102-Game Goalie & Market-Blend Audit

## 1. Goalie Transfer Weight Across 75 Active-Goalie Games
- **Empirical Transfer Weight (currently `0.40`):** **`1.233 ± 0.799`** (intercept `+0.290`)
- **RMSE (w=0.00):** 2.6919 | **RMSE (w=0.40):** 2.6717 | **RMSE (w=0.80):** 2.6613 | **RMSE (w=1.00):** 2.6598

## 2. Simulated Decision Audit (43 Games w/ Book Line & Vig)

| Spec (`alpha * Model + (1-alpha) * Book`) | Plays | W-L-P | Win % | Units | ROI % | Brier vs Book |
|:---|---:|:---|---:|---:|---:|---:|
| Goalie+Skater · a=1.00 (edge>=0.30) | 11 | 5-6-0 | 45.5% | -1.35u | -12.3% | 0.26582 |
| Goalie+Skater · a=0.65 (edge>=0.30) | 3 | 2-1-0 | 66.7% | +1.24u | +41.3% | 0.25777 |
| Goalie+Skater · a=0.50 (edge>=0.30) | 0 | 0-0-0 | 0.0% | +0.00u | +0.0% | 0.25479 |
| Goalie+Skater · a=0.35 (edge>=0.30) | 0 | 0-0-0 | 0.0% | +0.00u | +0.0% | 0.25212 |
| Goalie+Skater · a=0.50 (edge>=0.50) | 0 | 0-0-0 | 0.0% | +0.00u | +0.0% | 0.25479 |
| Goalie Only (No Skaters) · a=1.00 (edge>=0.30) | 9 | 4-5-0 | 44.4% | -1.09u | -12.1% | 0.26430 |
| Goalie Only (No Skaters) · a=0.65 (edge>=0.30) | 0 | 0-0-0 | 0.0% | +0.00u | +0.0% | 0.25708 |
| Goalie Only (No Skaters) · a=0.50 (edge>=0.30) | 0 | 0-0-0 | 0.0% | +0.00u | +0.0% | 0.25436 |
| Goalie Only (No Skaters) · a=0.35 (edge>=0.30) | 0 | 0-0-0 | 0.0% | +0.00u | +0.0% | 0.25190 |
| Goalie Only (No Skaters) · a=0.50 (edge>=0.50) | 0 | 0-0-0 | 0.0% | +0.00u | +0.0% | 0.25436 |
