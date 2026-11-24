# Per-Season Drift & Bias Audit (2024 vs 2025 vs 2026)

## 1. Feature Mean Shift (2021-2025 vs 2026)
| Feature | 2021-2025 Mean | 2026 Mean | Diff |
|:---|---:|---:|---:|
| away_proj_fxGF | 1.9953 | 2.0041 | +0.0088 |
| away_proj_sp_fxGF | 0.9720 | 1.0361 | +0.0641 |
| away_proj_hdGF | 0.5419 | 0.4879 | -0.0541 |
| home_proj_fxGF | 1.9956 | 1.9907 | -0.0048 |
| home_proj_hdGF | 0.5419 | 0.4825 | -0.0595 |
| sportsbook_total_goals | 6.2418 | 6.3828 | +0.1410 |

## 2. Walk-Forward Per-Season Bias & RMSE
| Model | Season | Games | Avg Actual | Avg Pred | Bias (Pred-Act) | RMSE |
|:---|---:|---:|---:|---:|---:|---:|
| v2 (8-feat Ridge a=1) | 2024 | 1312 | 6.081 | 6.242 | +0.162 | 2.3181 |
| v2 (8-feat Ridge a=1) | 2025 | 1312 | 6.254 | 6.165 | -0.089 | 2.2932 |
| v2 (8-feat Ridge a=1) | 2026 | 384 | 6.383 | 6.296 | -0.087 | 2.3240 |
| **v2 (8-feat Ridge a=1)** | **ALL** | **3008** | **6.195** | **6.216** | **+0.021** | **2.3080** |
| v3 (12-feat Ridge a=10) | 2024 | 1312 | 6.081 | 6.130 | +0.049 | 2.3128 |
| v3 (12-feat Ridge a=10) | 2025 | 1312 | 6.254 | 6.145 | -0.109 | 2.2932 |
| v3 (12-feat Ridge a=10) | 2026 | 384 | 6.383 | 6.413 | +0.030 | 2.3157 |
| **v3 (12-feat Ridge a=10)** | **ALL** | **3008** | **6.195** | **6.173** | **-0.022** | **2.3047** |
| v3_scaled (12-feat StandardScaler+RidgeCV) | 2024 | 1312 | 6.081 | 6.169 | +0.088 | 2.3142 |
| v3_scaled (12-feat StandardScaler+RidgeCV) | 2025 | 1312 | 6.254 | 6.147 | -0.107 | 2.2935 |
| v3_scaled (12-feat StandardScaler+RidgeCV) | 2026 | 384 | 6.383 | 6.411 | +0.028 | 2.3160 |
| **v3_scaled (12-feat StandardScaler+RidgeCV)** | **ALL** | **3008** | **6.195** | **6.190** | **-0.005** | **2.3054** |
