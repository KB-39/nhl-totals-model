# 🏒 NHL Totals Signals: 2026-11-20
*Updated: Nov 20, 07:57 AM CT | 🟢 Live MoneyPuck Synced (74 goalies, Bayesian 2025+2026 blend) | 🟡 Cached/Fallback Lines (12 total cached)*

## 🏆 Performance HUD (116 Games)
> **All-Time:** **92-67 (57.9%)** | **Directional:** **44-29 (60.3%)** | **Last 10:** 6-4 (60.0%) | **Streak:** 🔥 W1
> **Last 7d:** 37-26 (58.7%) | **Goalie A/B:** 2-2 (50.0%) *(Traps: 1/1)*

*No games scheduled for 2026-11-20.*

<details>
<summary>📅 Latest Slate (2026-11-18): <strong>2-3 (40.0%)</strong> — Tap to expand</summary>

- **BOS @ DET** | Base: 6.22 | Final: **5** | O5.5 (58.0%) ❌ | U6.5 (55.4%) ✅
- **MTL @ NJD** | Base: 6.42 *(🔒 Goalie Adj: 6.19)* | Final: **5** | O5.5 (61.3%) ❌
- **COL @ UTA** | Base: 6.05 | Final: **5** | O5.5 (55.1%) ❌ | U6.5 (58.4%) ✅

</details>

<details>
<summary>📊 Signal Strength Tier Breakdown — Tap to expand</summary>

| Signal Tier (Pure xG) | Record | Win % | Expected % |
|:---|:---:|:---:|:---:|
| 🔥🔥 Tier 1 (60.0%+) | 23-17 | **57.5%** | 61.3% |
| ⚡ Tier 2 (57.5%–59.9%) | 28-25 | **52.8%** | 58.8% |
| ✅ Tier 3 (55.0%–57.4%) | 41-25 | **62.1%** | 56.3% |

</details>

<details>
<summary>🔮 Tomorrow's Early Lookahead (2026-11-21 — 14 Games) — Tap to expand</summary>

*Early pure xG baseline (before tomorrow's goalie news):*

- 🔥🔥 *Over 5.5:* **PIT @ NSH** (5:00 PM CT) | Base: 6.73 (**65.0%**) | Proj: PIT 3.28 - NSH 3.45
- 🔥🔥 *Over 5.5:* **WSH @ BOS** (6:00 PM CT) | Base: 6.54 (**62.1%**) | Proj: WSH 3.22 - BOS 3.32
- 🔥🔥 *Over 5.5:* **CHI @ CGY** (2:30 PM CT) | Base: 6.48 (**61.1%**) | Proj: CHI 3.06 - CGY 3.42
- ⚡ *Over 5.5:* **ANA @ UTA** (8:00 PM CT) | Base: 6.41 (**59.9%**) | Proj: ANA 3.01 - UTA 3.40
- ⚡ *Over 5.5:* **SEA @ SJS** (9:00 PM CT) | Base: 6.4 (**59.8%**) | Proj: SEA 2.88 - SJS 3.52
- ⚡ *Over 5.5:* **NYI @ DET** (6:00 PM CT) | Base: 6.38 (**59.5%**) | Proj: NYI 3.10 - DET 3.28
- ⚡ *Over 5.5:* **MIN @ VAN** (9:00 PM CT) | Base: 6.36 (**59.1%**) | Proj: MIN 3.61 - VAN 2.75
- ⚡ *Under 6.5:* **LAK @ OTT** (6:00 PM CT) | Base: 6.0 (**58.1%**) | Proj: LAK 2.75 - OTT 3.25
- ⚡ *Over 5.5:* **CBJ @ TOR** (6:00 PM CT) | Base: 6.29 (**57.9%**) | Proj: CBJ 3.03 - TOR 3.26
- ⚡ *Over 5.5:* **PHI @ MTL** (6:00 PM CT) | Base: 6.29 (**57.9%**) | Proj: PHI 2.81 - MTL 3.48
- ✅ *Over 5.5:* **NJD @ STL** (6:00 PM CT) | Base: 6.24 (**57.1%**) | Proj: NJD 3.21 - STL 3.03
- ✅ *Over 5.5:* **VGK @ WPG** (6:00 PM CT) | Base: 6.24 (**57.1%**) | Proj: VGK 3.13 - WPG 3.11
- *No Clear Edge / Toss-Ups:* EDM @ CAR (6.15), BUF @ FLA (6.15)

</details>

<details>
<summary>🧠 Quantitative Model Architecture & Specs — Tap to expand</summary>

- **Core Engine:** 8-feature Joint Ridge Regression trained on modern-era seasons (2021+).
- **Settlement Target:** Sportsbook-Settled Totals (`actual_total_goals` + 1.0 for shootout deciders).
- **Features:** 5v5 Score-Venue Flurry-Adjusted xGF/xGA & Special Teams xGF/xGA (`All - 5v5`).
- **Temporal Weighting:** Exponential Moving Average (`halflife=15`) blended 50/50 with season-to-date.
- **Probability Engine:** Empirical goal distribution exponentially tilted via Brent's method.
- **Goalie Layer:** Bayesian 2025+2026 GSAx/60 net-specific suppression scaled by `0.40x` transfer weight.
- **Integrity:** Strict pre-puck-drop freezing (`now < start_time_utc`) with zero look-ahead bias.

</details>
