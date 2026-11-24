# Skater Layer Split-Half Out-of-Sample Validation & Live Dry-Run

- **EB Constant:** `K_skater = 245.0` mins | **1st-Half Fitted Weight:** `w = 0.757`
- **Unseen 2nd-Half Sample:** 141 games

| Spec on Unseen 2nd Half | RMSE | Brier O5.5 | Brier U6.5 |
|:---|---:|---:|---:|
| No Skaters (w=0.00) | 2.4520 | 0.23646 | 0.24713 |
| 1st-Half Empirical (w=0.757) | 2.4517 | 0.23062 | 0.24276 |
| Conservative Half (w=0.50) | 2.4441 | 0.23166 | 0.24313 |
| Full On-Off (w=1.00) | 2.4662 | 0.23048 | 0.24339 |

## Live ESPN Injuries Dry-Run (Out / IR / Susp Only)

| date | matchup | v3_goalie | raw_sk_delta | w05_proj | key_absences |
|---|---|---|---|---|---|
| 2026-11-24 | VGK @ EDM | 6.24 | -0.146 | 6.17 | EDM:Zach Hyman(-0.15) |
| 2026-11-25 | WPG @ BOS | 6.64 | 0.376 | 6.83 | WPG:Dylan DeMelo(+0.12), WPG:Isak Rosen(+0.19), BOS:James Hagens(+0.06) |
| 2026-11-25 | NYR @ BUF | 6.43 | -0.029 | 6.42 | NYR:Pavel Dorofeyev(-0.29), NYR:Oliver Bjorkstrand(+0.08), NYR:Alberts Smits(+0.13), BUF:Konsta Helenius(+0.05) |
| 2026-11-25 | CAR @ TBL | 6.42 | -0.588 | 6.13 | CAR:Nikolaj Ehlers(-0.17), TBL:Conor Geekie(+0.19), TBL:Brandon Hagel(-0.61) |
| 2026-11-25 | OTT @ FLA | 6.18 | 0.097 | 6.23 | OTT:Warren Foegele(+0.09) |
| 2026-11-25 | STL @ NYI | 6.53 | -0.334 | 6.36 | STL:Connor McMichael(-0.06), NYI:Kyle Palmieri(-0.26) |
| 2026-11-25 | CGY @ PIT | 6.88 | 0.178 | 6.97 | CGY:Martin Pospisil(+0.13), CGY:Kevin Bahl(-0.05), PIT:Bryan Rust(-0.07), PIT:Nick Robertson(+0.13), PIT:Elmer Soderblom(+0.04) |
| 2026-11-25 | PHI @ WSH | 6.53 | -0.174 | 6.44 | WSH:Jordan Kyrou(-0.20) |
| 2026-11-25 | NJD @ CBJ | 6.6 | 0.152 | 6.68 | NJD:Anthony Mantha(+0.06), NJD:Johnathan Kovacevic(+0.09) |
| 2026-11-25 | VAN @ DET | 6.69 | 0.098 | 6.74 | VAN:Brendan Gallagher(+0.10) |
| 2026-11-25 | NSH @ DAL | 6.36 | 0.221 | 6.47 | DAL:Lian Bichsel(+0.22) |
| 2026-11-25 | UTA @ MIN | 6.49 | -0.001 | 6.49 | UTA:Michael Carcone(+0.05), UTA:Nick Schmaltz(-0.21), UTA:Nate Schmidt(+0.16), MIN:Quinn Hughes(-0.09), MIN:Olli Maatta(+0.07) |
| 2026-11-25 | MTL @ COL | 6.75 | -1.107 | 6.2 | MTL:Josh Anderson(-0.04), MTL:Chris Kreider(-0.09), COL:Cale Makar(-0.47), COL:Nathan MacKinnon(-0.53), COL:Josh Manson(+0.04) |
| 2026-11-25 | CHI @ SEA | 6.78 | 0.03 | 6.79 | CHI:Connor Bedard(-0.14), CHI:Wyatt Kaiser(+0.25), SEA:Jared McCann(-0.08) |
| 2026-11-25 | SJS @ ANA | 6.84 | -0.018 | 6.83 | SJS:Jacob Trouba(+0.07), SJS:Kiefer Sherwood(+0.07), ANA:Beckett Sennecke(-0.23), ANA:A.J. Greer(+0.04) |
