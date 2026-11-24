import os
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
import config


def audit():
    report = [f"# COMPLETE v4.0 SYSTEM AUDIT", f"*Run Time (UTC): {config.get_utc_timestamp()}*", ""]

    # 1. Data & Live Feed Integrity
    report.append("## 1. Data & Feed Integrity")
    files_to_check = [
        "historical_games.csv", "model_features.csv", "schedule.csv",
        "market_lines.csv", "dfo_snapshots.csv", "projections.csv",
        "predictions_log.csv", "graded_predictions.csv"
    ]
    for file in files_to_check:
        path = os.path.join(config.DATA_DIR, file)
        if os.path.exists(path):
            df = pd.read_csv(path)
            report.append(f"- **{file}**: GREEN ({len(df)} rows, {len(df.columns)} columns)")
        else:
            report.append(f"- **{file}**: YELLOW (File does not exist)")

    for txt_name in ("goalie_source.txt", "skater_source.txt", "market_source.txt"):
        tpath = os.path.join(config.DATA_DIR, txt_name)
        if os.path.exists(tpath):
            with open(tpath, "r", encoding="utf-8") as f:
                report.append(f"- **{txt_name}**: {f.read().strip()}")

    # 2. Temporal & Anti-Lookahead Integrity
    report.append("\n## 2. Temporal & Anti-Lookahead Integrity")
    feat_path = os.path.join(config.DATA_DIR, "model_features.csv")
    if os.path.exists(feat_path):
        df_feat = pd.read_csv(feat_path)
        leaks_xg = df_feat[round(df_feat["away_proj_fxGF"], 4) == round(df_feat["away_5v5_fxGF"], 4)]
        leaks_hd = df_feat[round(df_feat["away_proj_hdGF"], 4) == round(df_feat["away_5v5_hdGF"], 4)]
        pct_xg = (len(leaks_xg) / len(df_feat)) * 100.0 if len(df_feat) else 0.0
        pct_hd = (len(leaks_hd) / len(df_feat)) * 100.0 if len(df_feat) else 0.0
        status = "GREEN" if (pct_xg <= 1.0 and pct_hd <= 1.0) else "RED"
        report.append(f"- **Feature `shift(1)` Check:** {status} (fxGF exact={round(pct_xg, 2)}%, hdGF exact={round(pct_hd, 2)}%)")

    # 3. Production Model State (v4.0: 12-Feature Ridge alpha=10.0)
    report.append("\n## 3. Core Model State (v4.0)")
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

        report.append("- **Algorithm**: Ridge Regression (`alpha=10.0`, 12-Feature 5v5+ST+HD)")
        report.append(f"- **Target**: `{target_col}`")
        report.append(f"- **Training Sample (2021+)**: {len(clean_df)} games")
        for f, c in zip(features, model.coef_):
            report.append(f"- **{f}**: {round(float(c), 4)}")
        report.append(f"- **Intercept**: {round(float(model.intercept_), 4)}")

    # 4. Live Projections & Active Injury Gate Check
    report.append("\n## 4. Live Projections & Injury Audit")
    proj_path = os.path.join(config.DATA_DIR, "projections.csv")
    if os.path.exists(proj_path):
        proj = pd.read_csv(proj_path)
        bad_picks = proj[
            proj["official_pick"].astype(str).str.upper().str.startswith(("OVER ", "UNDER "))
            & ((proj["goalies_verified"].astype(str).str.lower() != "true") | proj["book_line"].isna())
        ]
        report.append(f"- **Active Projected Games:** {len(proj)}")
        report.append(f"- **Invalid Official Picks (unverified goalie or missing line):** {len(bad_picks)} ({'GREEN' if len(bad_picks) == 0 else 'RED'})")
        if "skater_delta" in proj.columns:
            inj_games = proj[proj["skater_delta"].abs() >= 0.05]
            report.append(f"- **Games w/ Skater Injury Adj (|delta| >= 0.05):** {len(inj_games)}")
            for _, r in inj_games.iterrows():
                report.append(f"  - `{r['date']}` **{r['away']} @ {r['home']}**: `{r['skater_delta']:+.3f}` ({r.get('skater_notes', '')})")

    # 5. Forward Ledger & Pre-Puck-Drop Lock Check
    report.append("\n## 5. Forward Ledger & Pre-Puck-Drop Lock Audit")
    log_path = os.path.join(config.DATA_DIR, "predictions_log.csv")
    if os.path.exists(log_path):
        preds = pd.read_csv(log_path)
        dupes = int(preds.duplicated(subset=["game_id"]).sum()) if "game_id" in preds.columns else -1
        logged_dt = pd.to_datetime(preds["logged_at_utc"], utc=True, errors="coerce")
        start_dt = pd.to_datetime(preds["start_time_utc"], utc=True, errors="coerce")
        valid_ts = logged_dt.notna() & start_dt.notna()
        post_start_leaks = int((logged_dt[valid_ts] >= start_dt[valid_ts]).sum())

        report.append(f"- **Total Pregame Snapshots:** {len(preds)}")
        report.append(f"- **Duplicate game_ids:** {dupes} ({'GREEN' if dupes == 0 else 'RED'})")
        report.append(f"- **Post-Puck-Drop Logging Violations (`logged >= start`):** {post_start_leaks} ({'GREEN' if post_start_leaks == 0 else 'RED'})")

    graded_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    if os.path.exists(graded_path):
        gd = pd.read_csv(graded_path)
        y_col = "settlement_total_goals" if "settlement_total_goals" in gd.columns else "actual_total_goals"
        sub = gd.dropna(subset=["fair_total", "fair_total_goalie", y_col]).copy()
        if not sub.empty:
            rmse_base = float(np.sqrt(np.mean((sub[y_col] - sub["fair_total"]) ** 2)))
            rmse_goalie = float(np.sqrt(np.mean((sub[y_col] - sub["fair_total_goalie"]) ** 2)))
            report.append(f"- **Graded Games w/ Base & Goalie:** {len(sub)}")
            report.append(f"- **Live Forward RMSE (Base xG):** {round(rmse_base, 4)}")
            report.append(f"- **Live Forward RMSE (+ Goalies):** {round(rmse_goalie, 4)}")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    with open(os.path.join(config.REPORTS_DIR, "system_audit.md"), "w") as f:
        f.write("\n".join(report) + "\n")


if __name__ == "__main__":
    audit()
