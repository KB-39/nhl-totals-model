# 🏒 NHL Totals Command Center
*Nov 23, 05:41 PM CT | Feeds: 🟢 Live MoneyPuck & ESPN Synced*

[![Run Projections](https://img.shields.io/badge/Run_Projections-238636?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/KB-39/nhl-totals-model/actions/workflows/phase7_project.yml) [![Score Yesterday](https://img.shields.io/badge/Score_Yesterday-1f6feb?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/KB-39/nhl-totals-model/actions/workflows/phase2_pipeline.yml)

## 🏆 Performance HUD (147 Graded Games)
| All-Time (>55%) | Directional | Last 7 Days | Last 10 | Streak |
|:---:|:---:|:---:|:---:|:---:|
| **116-80 (59.2%)** | **62-36 (63.3%)** | **36-22 (62.1%)** | **6-4 (60.0%)** | **🔥 W1** |

---

## 🎯 Today's Action Card
> 🎯 **Alt O5.5 (60%)** — **CBJ @ NJD** (6:00pm CT) | Model: **6.43** vs Book: **6.5** *(Proj: CBJ 2.76 - NJD 3.67)*

---

## 📋 Today's Master Slate Table
| Time | Matchup | Goalies (Away / Home) | Model | Book | Model Call |
|:---|:---|:---|:---:|:---:|:---|
| 6:00pm CT | **CBJ @ NJD** | 🟢 Talbot (-0.04) / 🟢 Hellebuyck (+0.02) | **6.43** | 6.5 | 🎯 **Alt O5.5 (60%)** |
| 6:30pm CT | **LAK @ MTL** | ⚪ Kuemper (+0.00) / 🟢 Dobes (+0.09) | **6.23** | 6.5 | ⏳ Pass (No Edge) |
| 6:30pm CT | **CGY @ OTT** | 🟢 Cooley (+0.32) / 🟢 Ullmark (+0.15) | **5.91** | 5.5 | ➖ Pass (Priced In) |
| 6:30pm CT | **TOR @ NYI** | 🟢 Stolarz (-0.12) / 🟡 Sorokin (+0.45) | **6.31** | 6.5 | ➖ Pass (Priced In) |
| 6:30pm CT | **UTA @ WPG** | 🟢 Cossa (-0.11) / 🟡 Skinner (+0.10) | **6.33** | 6.5 | ➖ Pass (Priced In) |
| 8:40pm CT | **ANA @ SEA** | ⚪ Dostal (+0.00) / 🟡 Daccord (-0.19) | **6.54** | 6.5 | ⏳ Pass (No Edge) |
| 9:00pm CT | **MIN @ SJS** | 🟢 Gustavsson (+0.02) / 🟢 Askarov (-0.14) | **6.33** | 6.5 | ➖ Pass (Priced In) |

---

## 📂 Archive & Deep Dives (Tap to Expand)
<details>
<summary>📅 Latest Slate (2026-11-22): <strong>4-3 (57.1%)</strong> — Tap to expand</summary>

- **CAR @ NYR** | Fair: 6.14 | Final: **7** | O5.5 (55.4%) ✅ | U6.5 (55.6%) ❌
- **BUF @ TBL** | Fair: 6.32 | Final: **8** | O5.5 (58.5%) ✅
- **EDM @ STL** | Fair: 6.16 | Final: **9** | O5.5 (55.7%) ✅ | U6.5 (55.2%) ❌
- **PIT @ DAL** | Fair: 6.34 | Final: **1** | O5.5 (58.8%) ❌
- **CHI @ VAN** | Fair: 6.55 | Final: **9** | O5.5 (62.2%) ✅

</details>

<details>
<summary>📊 Signal Strength Tier Breakdown — Tap to expand</summary>

| Signal Tier (Pure xG) | Record | Win % | Expected % |
|:---|:---:|:---:|:---:|
| 🔥🔥 Tier 1 (60.0%+) | 32-19 | **62.7%** | 61.6% |
| ⚡ Tier 2 (57.5%–59.9%) | 36-31 | **53.7%** | 58.8% |
| ✅ Tier 3 (55.0%–57.4%) | 48-30 | **61.5%** | 56.2% |

</details>

<details>
<summary>🔮 Tomorrow's Early Lookahead (2026-11-24 — 1 Games) — Tap to expand</summary>

| Time | Matchup | Base xG | Early Lean |
|:---|:---|:---:|:---|
| 7:00pm CT | **VGK @ EDM** | 6.00 | ⚡ Under 6.5 (58.1%) |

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
