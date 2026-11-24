# Next-Level R&D Lab: Shootout Decomposition, Schedule Density & Skater Feeds

## 1. Walk-Forward Experiments (2024-2026, 3,008 Games)
| Model | RMSE | Imp % | 95% Boot CI | 2026 RMSE |
|:---|---:|---:|:---:|---:|
| 0. Current v3.0 Champion | 2.3047 | +0.56% | [+0.26%, +0.85%] | 2.3157 |
| 1. Two-Stage Reg+OT + P(SO) | 2.3046 | +0.56% | [+0.26%, +0.84%] | 2.3161 |
| 2. v3.0 + Schedule Density/Rest | 2.3057 | +0.51% | [+0.19%, +0.83%] | 2.3165 |
| 3. Two-Stage + Schedule Density | 2.3055 | +0.52% | [+0.21%, +0.84%] | 2.3169 |

## 2. Free Skater & Injury Feed Probe
- **MoneyPuck 2026 Skaters:** GREEN (200 OK, key cols sample: `['name', 'team', 'situation', 'icetime', 'onIce_xGoalsPercentage', 'offIce_xGoalsPercentage', 'iceTimeRank', 'I_F_xGoals', 'I_F_flurryAdjustedxGoals', 'I_F_scoreVenueAdjustedxGoals']`)
- **ESPN NHL Injuries API:** GREEN (200 OK, 30 teams, 119 listed injuries)
