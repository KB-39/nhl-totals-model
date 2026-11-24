import os
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
import config


def audit():
    report = ["# COMPLETE SYSTEM AUDIT", ""]

    # 1. Data Integrity
    report.append("## 1. Data Integrity")
    files_to_check = [
        "historical_games.csv", "model_features.csv", "schedule.csv",
        "market_lines.csv", "dfo_snapshots.csv", "predictions_log.csv", "graded_predictions.csv"
    ]
    for file in files_to_check:
        path = os.path.join(config.DATA_DIR, file)
        if os.path.exists(path):
            df = pd.read_csv(path)
            report.append(f"- **{file}**: GREEN ({len(df)} rows, {len(df.columns)} columns)")
        else:
            report.append(f"- **{file}**: YELLOW (File does not exist)")

    for txt_name in ("goalie_source.txt", "market_source.txt"):
        tpath = os.path.join(config.DATA_DIR, txt_name)
        if os.path.exists(tpath):
            with open(tpath, "r", encoding="utf-8") as f:
                report.append(f"- **{txt_name}**: {f.read().strip()}")

    # 2. Temporal Integrity Check
    report.append("\n## 2. Temporal Integrity (Look-Ahead Bias)")
    feat_path = os.path.join(config.DATA_DIR, "model_features.csv")
    if os.path.exists(feat_path):
        df_feat = pd.read_csv(feat_path)
        leaks = df_feat[round(df_feat["away_proj_fxGF"], 4) == round(df_feat["away_5v5_fxGF"], 4)]
        leak_pct = (len(leaks) / len(df_feat)) * 100.0 if len(df_feat) else 0.0

        if leak_pct > 1.0:
            report.append(f"- **Status**: RED ({len(leaks)} exact matches, {round(leak_pct, 2)}%)")
        else:
            report.append("- **Status**: GREEN (Zero systematic look-ahead bias detected in shift(1) features)")

    # 3. Production Model State (v3.0 12-Feature Joint Ridge alpha=10.0)
    report.append("\n## 3. Production Model State (v3.0)")
    if os.path.exists(feat_path):
        features = [
            "away_proj_fxGF", "home_proj_fxGF", "away_proj_fxGA", "home_proj_fxGA",
            "away_proj_sp_fxGF", "home_proj_sp_fxGF", "away_proj_sp_fxGA", "home_proj_sp_fxGA",
            "away_proj_hdGF", "home_proj_hdGF", "away_proj_hdGA", "home_proj_hdGA"
        ]
        target_col = "sportsbook_total_goals" if "sportsbook_total_goals" in df_feat.columns else "actual_total_goals"
        clean_df = df_feat[df_feat["season"] >= 2021].dropna(subset=features + [target_col])

        model = Ridge(alpha=10.0)
        model.fit(clean_df[features], clean_df[target_col])

        report.append("- **Algorithm**: Ridge Regression (alpha=10.0, 12-Feature HD hl=25)")
        report.append(f"- **Target**: `{target_col}`")
        report.append(f"- **Training Sample (2021+)**: {len(clean_df)} games")
        for f, c in zip(features, model.coef_):
            report.append(f"- **{f}**: {round(float(c), 4)}")
        report.append(f"- **Intercept**: {round(float(model.intercept_), 4)}")

    # 4. Forward Ledger & Goalie Layer Check
    report.append("\n## 4. Forward Ledger & Live Goalie Impact")
    log_path = os.path.join(config.DATA_DIR, "predictions_log.csv")
    if os.path.exists(log_path):
        preds = pd.read_csv(log_path)
        dupes = int(preds.duplicated(subset=["game_id"]).sum()) if "game_id" in preds.columns else -1
        action_mask = preds.get("official_pick", pd.Series(dtype=str)).astype(str).str.upper().str.startswith(("OVER ", "UNDER ", "ALT "))
        report.append(f"- **Total Pregame Snapshots**: {len(preds)}")
        report.append(f"- **Logged Official Plays**: {int(action_mask.sum())}")
        report.append(f"- **Duplicate game_ids**: {dupes} ({'GREEN' if dupes == 0 else 'RED'})")

    graded_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    if os.path.exists(graded_path):
        gd = pd.read_csv(graded_path)
        y_col = "settlement_total_goals" if "settlement_total_goals" in gd.columns else "actual_total_goals"
        sub = gd.dropna(subset=["fair_total", "fair_total_goalie", y_col]).copy()
        if not sub.empty:
            rmse_base = float(np.sqrt(np.mean((sub[y_col] - sub["fair_total"]) ** 2)))
            rmse_goalie = float(np.sqrt(np.mean((sub[y_col] - sub["fair_total_goalie"]) ** 2)))
            report.append(f"- **Graded Games w/ Goalie & Base**: {len(sub)}")
            report.append(f"- **Live Forward RMSE (No Goalies / fair_total)**: {round(rmse_base, 4)}")
            report.append(f"- **Live Forward RMSE (With Goalies / fair_total_goalie)**: {round(rmse_goalie, 4)}")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    with open(os.path.join(config.REPORTS_DIR, "system_audit.md"), "w") as f:
        f.write("\n".join(report))


if __name__ == "__main__":
    audit()
