# research_lab.py
import os
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge, RidgeCV
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
import config


def run_drift_check():
    df = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
    df["season"] = df["season"].astype(int)
    df["game_date"] = pd.to_datetime(df["game_date"])
    target = "sportsbook_total_goals"

    f_v2 = [
        "away_proj_fxGF", "home_proj_fxGF", "away_proj_fxGA", "home_proj_fxGA",
        "away_proj_sp_fxGF", "home_proj_sp_fxGF", "away_proj_sp_fxGA", "home_proj_sp_fxGA",
    ]
    f_v3 = f_v2 + ["away_proj_hdGF", "home_proj_hdGF", "away_proj_hdGA", "home_proj_hdGA"]

    df = df.dropna(subset=f_v3 + [target]).copy()

    lines = ["# Per-Season Drift & Bias Audit (2024 vs 2025 vs 2026)", ""]

    # 1. Feature mean shift check (2021-2025 vs 2026)
    lines.append("## 1. Feature Mean Shift (2021-2025 vs 2026)")
    lines.append("| Feature | 2021-2025 Mean | 2026 Mean | Diff |")
    lines.append("|:---|---:|---:|---:|")
    pre = df[(df["season"] >= 2021) & (df["season"] < 2026)]
    cur = df[df["season"] == 2026]
    for col in ["away_proj_fxGF", "away_proj_sp_fxGF", "away_proj_hdGF", "home_proj_fxGF", "home_proj_hdGF", target]:
        m_pre = float(pre[col].mean())
        m_cur = float(cur[col].mean())
        lines.append(f"| {col} | {m_pre:.4f} | {m_cur:.4f} | {m_cur - m_pre:+.4f} |")

    # 2. Per-season walk-forward bias & RMSE
    lines.append("\n## 2. Walk-Forward Per-Season Bias & RMSE")
    lines.append("| Model | Season | Games | Avg Actual | Avg Pred | Bias (Pred-Act) | RMSE |")
    lines.append("|:---|---:|---:|---:|---:|---:|---:|")

    specs = [
        ("v2 (8-feat Ridge a=1)", f_v2, lambda: Ridge(alpha=1.0)),
        ("v3 (12-feat Ridge a=10)", f_v3, lambda: Ridge(alpha=10.0)),
        ("v3_scaled (12-feat StandardScaler+RidgeCV)", f_v3, lambda: Pipeline([
            ("s", StandardScaler()),
            ("r", RidgeCV(alphas=np.logspace(-1, 4, 25), cv=TimeSeriesSplit(n_splits=5)))
        ])),
    ]

    for name, feats, builder in specs:
        all_y, all_p = [], []
        for s in (2024, 2025, 2026):
            tr = df[(df["season"] >= 2021) & (df["season"] < s)].sort_values("game_date")
            te = df[df["season"] == s].sort_values("game_date")
            m = builder().fit(tr[feats], tr[target])
            p = m.predict(te[feats])
            y = te[target].values
            all_y.append(y)
            all_p.append(p)
            rmse = float(np.sqrt(mean_squared_error(y, p)))
            lines.append(
                f"| {name} | {s} | {len(te)} | {y.mean():.3f} | {p.mean():.3f} | {p.mean() - y.mean():+.3f} | {rmse:.4f} |"
            )
        ay = np.concatenate(all_y)
        ap = np.concatenate(all_p)
        lines.append(
            f"| **{name}** | **ALL** | **{len(ay)}** | **{ay.mean():.3f}** | **{ap.mean():.3f}** | **{ap.mean() - ay.mean():+.3f}** | **{np.sqrt(mean_squared_error(ay, ap)):.4f}** |"
        )

    out_path = os.path.join(config.REPORTS_DIR, "research_lab.md")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    print(run_drift_check())
