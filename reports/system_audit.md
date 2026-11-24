# COMPLETE v4.0 SYSTEM AUDIT
*Run Time (UTC): 2026-11-24T20:36:15.637389+00:00*

## 1. Data & Feed Integrity
- **historical_games.csv**: GREEN (21886 rows, 21 columns)
- **model_features.csv**: GREEN (21886 rows, 57 columns)
- **schedule.csv**: GREEN (427 rows, 6 columns)
- **market_lines.csv**: GREEN (53 rows, 7 columns)
- **dfo_snapshots.csv**: GREEN (4606 rows, 5 columns)
- **projections.csv**: GREEN (51 rows, 38 columns)
- **predictions_log.csv**: GREEN (155 rows, 38 columns)
- **graded_predictions.csv**: GREEN (154 rows, 45 columns)
- **goalie_source.txt**: 🟢 Live MoneyPuck Synced (79 goalies, EB K=9189m)
- **skater_source.txt**: 🟢 Skaters & ESPN Injuries (120 listed, K=245m)
- **market_source.txt**: 🟢 ESPN Market Lines (15 pregame lines, 15 w/ vig)

## 2. Temporal & Anti-Lookahead Integrity
- **Feature `shift(1)` Check:** GREEN (fxGF exact=0.0%, hdGF exact=0.02%)

## 3. Core Model State (v4.0)
- **Algorithm**: Ridge Regression (`alpha=10.0`, 12-Feature 5v5+ST+HD)
- **Target**: `sportsbook_total_goals`
- **Training Sample (2021+)**: 6944 games
- **away_proj_fxGF**: 0.7135
- **home_proj_fxGF**: 0.5794
- **away_proj_fxGA**: 0.6359
- **home_proj_fxGA**: 0.6147
- **away_proj_sp_fxGF**: 0.1457
- **home_proj_sp_fxGF**: 0.2351
- **away_proj_sp_fxGA**: 0.5664
- **home_proj_sp_fxGA**: 0.0211
- **away_proj_hdGF**: -1.3134
- **home_proj_hdGF**: -0.6194
- **away_proj_hdGA**: -0.2357
- **home_proj_hdGA**: 0.2836
- **Intercept**: 1.245

## 4. Live Projections & Injury Audit
- **Active Projected Games:** 51
- **Invalid Official Picks (unverified goalie or missing line):** 0 (GREEN)
- **Games w/ Skater Injury Adj (|delta| >= 0.05):** 33
  - `2026-11-24` **VGK @ EDM**: `-0.073` (EDM:Hyman(-0.07))
  - `2026-11-25` **WPG @ BOS**: `+0.188` (WPG:DeMelo(+0.06), WPG:Rosen(+0.09))
  - `2026-11-25` **CAR @ TBL**: `-0.294` (CAR:Ehlers(-0.09), TBL:Geekie(+0.09), TBL:Hagel(-0.30))
  - `2026-11-25` **STL @ NYI**: `-0.167` (NYI:Palmieri(-0.13))
  - `2026-11-25` **CGY @ PIT**: `+0.089` (CGY:Pospisil(+0.07), PIT:Robertson(+0.07))
  - `2026-11-25` **PHI @ WSH**: `-0.087` (WSH:Kyrou(-0.10))
  - `2026-11-25` **NJD @ CBJ**: `+0.076` (NJD:Kovacevic(+0.05))
  - `2026-11-25` **NSH @ DAL**: `+0.111` (DAL:Bichsel(+0.11))
  - `2026-11-25` **MTL @ COL**: `-0.553` (MTL:Kreider(-0.04), COL:Makar(-0.24), COL:MacKinnon(-0.27))
  - `2026-11-27` **TOR @ BOS**: `+0.061` (TOR:Sissons(+0.05))
  - `2026-11-27` **CGY @ NJD**: `+0.116` (CGY:Pospisil(+0.07), NJD:Kovacevic(+0.05))
  - `2026-11-27` **DAL @ STL**: `+0.080` (DAL:Bichsel(+0.11))
  - `2026-11-27` **OTT @ TBL**: `-0.160` (OTT:Foegele(+0.04), TBL:Geekie(+0.09), TBL:Hagel(-0.30))
  - `2026-11-27` **FLA @ WSH**: `-0.087` (WSH:Kyrou(-0.10))
  - `2026-11-27` **COL @ MIN**: `-0.495` (COL:Makar(-0.24), COL:MacKinnon(-0.27), MIN:Hughes(-0.04))
  - `2026-11-27` **LAK @ ANA**: `-0.138` (LAK:Gustafsson(-0.05), ANA:Sennecke(-0.12))
  - `2026-11-27` **VGK @ SJS**: `+0.083` (nan)
  - `2026-11-27` **PIT @ BUF**: `+0.074` (PIT:Robertson(+0.07))
  - `2026-11-27` **SEA @ EDM**: `-0.112` (EDM:Hyman(-0.07))
  - `2026-11-28` **MTL @ VGK**: `-0.068` (MTL:Kreider(-0.04))
  - `2026-11-28` **TBL @ FLA**: `-0.209` (TBL:Geekie(+0.09), TBL:Hagel(-0.30))
  - `2026-11-28` **WPG @ NJD**: `+0.234` (WPG:DeMelo(+0.06), WPG:Rosen(+0.09), NJD:Kovacevic(+0.05))
  - `2026-11-28` **TOR @ PIT**: `+0.080` (TOR:Sissons(+0.05), PIT:Robertson(+0.07))
  - `2026-11-28` **WSH @ STL**: `-0.117` (WSH:Kyrou(-0.10))
  - `2026-11-28` **NYI @ PHI**: `-0.136` (NYI:Palmieri(-0.13))
  - `2026-11-28` **UTA @ DAL**: `+0.120` (UTA:Schmaltz(-0.10), UTA:Schmidt(+0.08), DAL:Bichsel(+0.11))
  - `2026-11-28` **SJS @ COL**: `-0.402` (COL:Makar(-0.24), COL:MacKinnon(-0.27))
  - `2026-11-28` **ANA @ LAK**: `-0.138` (ANA:Sennecke(-0.12), LAK:Gustafsson(-0.05))
  - `2026-11-28` **EDM @ SEA**: `-0.112` (EDM:Hyman(-0.07))
  - `2026-11-29` **VAN @ BOS**: `+0.079` (VAN:Gallagher(+0.05))
  - `2026-11-30` **CAR @ NYR**: `-0.126` (CAR:Ehlers(-0.09), NYR:Dorofeyev(-0.15), NYR:Bjorkstrand(+0.04), NYR:Smits(+0.06))
  - `2026-11-30` **CHI @ WPG**: `+0.212` (CHI:Bedard(-0.07), CHI:Kaiser(+0.12), WPG:DeMelo(+0.06), WPG:Rosen(+0.09))
  - `2026-11-30` **MTL @ UTA**: `-0.059` (MTL:Kreider(-0.04), UTA:Schmaltz(-0.10), UTA:Schmidt(+0.08))

## 5. Forward Ledger & Pre-Puck-Drop Lock Audit
- **Total Pregame Snapshots:** 155
- **Duplicate game_ids:** 0 (GREEN)
- **Post-Puck-Drop Logging Violations (`logged >= start`):** 0 (GREEN)
- **Graded Games w/ Base & Goalie:** 59
- **Live Forward RMSE (Base xG):** 2.6291
- **Live Forward RMSE (+ Goalies):** 2.6098
