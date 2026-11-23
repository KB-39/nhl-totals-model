# 🏒 NHL Totals Command Center
*Nov 23, 06:30 AM CT | Feeds: 🟢 Live MoneyPuck & ESPN Synced*

[![Run Projections](https://img.shields.io/badge/Run_Projections-238636?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/KB-39/nhl-totals-model/actions/workflows/phase7_project.yml) [![Score Yesterday](https://img.shields.io/badge/Score_Yesterday-1f6feb?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/KB-39/nhl-totals-model/actions/workflows/phase2_pipeline.yml)

## 🏆 Performance HUD (142 Graded Games)
| All-Time (>55%) | Directional | Last 7 Days | Last 10 | Streak |
|:---:|:---:|:---:|:---:|:---:|
| **112-77 (59.3%)** | **60-35 (63.2%)** | **36-20 (64.3%)** | **8-2 (80.0%)** | **🔥 W2** |

---

## 🎯 Today's Action Card
> *No verified edges active right now. Check table below as goalies confirm.*

---

## 📋 Today's Master Slate Table
| Time | Matchup | Goalies (Away / Home) | Model | Book | Model Call |
|:---|:---|:---|:---:|:---:|:---|
| 6:00pm CT | **CBJ @ NJD** | ⚪ Talbot (+0.00) / ⚪ Hellebuyck (+0.00) | **6.42** | 6.5 | ⏳ Pass (No Edge) |
| 6:30pm CT | **LAK @ MTL** | ⚪ Forsberg (+0.00) / ⚪ Fowler (+0.00) | **6.23** | 6.5 | ⏳ Pass (No Edge) |
| 6:30pm CT | **CGY @ OTT** | ⚪ Wolf (+0.00) / ⚪ Ullmark (+0.00) | **6.11** | 5.5 | ⏳ Lean O5.5 (+0.61) |
| 6:30pm CT | **TOR @ NYI** | ⚪ Stolarz (+0.00) / ⚪ Sorokin (+0.00) | **6.44** | 6.5 | ⏳ Pass (No Edge) |
| 6:30pm CT | **UTA @ WPG** | ⚪ Cossa (+0.00) / ⚪ Skinner (+0.00) | **6.33** | 6.5 | ⏳ Pass (No Edge) |
| 8:40pm CT | **ANA @ SEA** | ⚪ Husso (+0.00) / ⚪ Grubauer (+0.00) | **6.53** | 6.5 | ⏳ Pass (No Edge) |
| 9:00pm CT | **MIN @ SJS** | ⚪ Wallstedt (+0.00) / ⚪ Nedeljkovic (+0.00) | **6.27** | 6.5 | ⏳ Pass (No Edge) |

---

## 📂 Archive & Deep Dives (Tap to Expand)
<details>
<summary>📅 Latest Slate (2026-11-21): <strong>12-4 (75.0%)</strong> — Tap to expand</summary>

- **EDM @ CAR** | Fair: 6.17 | Final: **11** | O5.5 (55.9%) ✅ | U6.5 (55.1%) ❌
- **CHI @ CGY** | Fair: 6.47 | Final: **7** | O5.5 (60.9%) ✅
- **BUF @ FLA** | Fair: 6.17 | Final: **7** | O5.5 (55.9%) ✅ | U6.5 (55.1%) ❌
- **PIT @ NSH** | Fair: 6.75 | Final: **7** | O5.5 (65.4%) ✅
- **WSH @ BOS** | Fair: 6.55 | Final: **12** | O5.5 (62.2%) ✅
- **CBJ @ TOR** | Fair: 6.29 | Final: **7** | O5.5 (58.0%) ✅
- **PHI @ MTL** | Fair: 6.29 | Final: **7** | O5.5 (58.0%) ✅
- **LAK @ OTT** | Fair: 5.97 | Final: **6** | U6.5 (58.6%) ✅
- **NYI @ DET** | Fair: 6.39 | Final: **5** | O5.5 (59.6%) ❌
- **NJD @ STL** | Fair: 6.28 | Final: **15** | O5.5 (57.8%) ✅
- **VGK @ WPG** | Fair: 6.26 | Final: **9** | O5.5 (57.5%) ✅
- **ANA @ UTA** | Fair: 6.40 | Final: **5** | O5.5 (59.8%) ❌
- **MIN @ VAN** | Fair: 6.37 | Final: **7** | O5.5 (59.3%) ✅
- **SEA @ SJS** | Fair: 6.43 | Final: **7** | O5.5 (60.3%) ✅

</details>

<details>
<summary>📊 Signal Strength Tier Breakdown — Tap to expand</summary>

| Signal Tier (Pure xG) | Record | Win % | Expected % |
|:---|:---:|:---:|:---:|
| 🔥🔥 Tier 1 (60.0%+) | 31-19 | **62.0%** | 61.6% |
| ⚡ Tier 2 (57.5%–59.9%) | 35-30 | **53.8%** | 58.8% |
| ✅ Tier 3 (55.0%–57.4%) | 46-28 | **62.2%** | 56.3% |

</details>

<details>
<summary>🔮 Tomorrow's Early Lookahead (2026-11-24 — 1 Games) — Tap to expand</summary>

| Time | Matchup | Base xG | Early Lean |
|:---|:---|:---:|:---|
| 7:00pm CT | **VGK @ EDM** | 5.99 | ⚡ Under 6.5 (58.2%) |

</details>

<details>
<summary>🧠 Quantitative Model Architecture & Specs — Tap to expand</summary>

- **Core Engine:** 8-dimension Joint Ridge Regression trained on modern-era seasons (2021+).
- **Settlement Target:** Sportsbook-Settled Totals (`actual_total_goals` + 1.0 for shootout deciders).
- **Features:** 5v5 Score-Venue Flurry-Adjusted xGF/xGA & Special Teams xGF/xGA (`All - 5v5`).
- **Temporal Weighting:** Exponential Moving Average (`halflife=15`) blended 50/50 with season expanding mean.
- **Probability Engine:** Empirical goal distribution (PMF) exponentially tilted via Brent's method to match expected mean.
- **Goalie Layer:** Bayesian-stabilized 2025+2026 GSAx/60 net-specific suppression scaled by `0.40x` transfer weight.
- **Data Integrity:** Strict pre-puck-drop freezing (`now < start_time_utc`) preventing all look-ahead bias.

</details>

---
*Legend: 🔥 Over | 🧊 Under | 🎯 Alt Line | 🟢 Confirmed | 🟡 Projected | ⚪ Unknown | 🔋 Back-to-Back*
