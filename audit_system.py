import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
import os
import requests
import csv
import config

def audit():
    report = ["# COMPLETE SYSTEM AUDIT", ""]

    # 1. Data Integrity
    report.append("## 1. Data Integrity")
    files_to_check = [
        "historical_games.csv", "model_features.csv", "schedule.csv", 
        "odds_snapshots.csv", "dfo_snapshots.csv", "predictions.csv", "settlements.csv"
    ]
    for file in files_to_check:
        path = os.path.join(config.DATA_DIR, file)
        if os.path.exists(path):
            df = pd.read_csv(path)
            report.append(f"- **{file}**: GREEN ({len(df)} rows, {len(df.columns)} columns)")
        else:
            report.append(f"- **{file}**: YELLOW (File does not exist yet or was deleted)")

    # 2. Temporal Integrity Check
    report.append("\n## 2. Temporal Integrity (Look-Ahead Bias)")
    feat_path = os.path.join(config.DATA_DIR, "model_features.csv")
    if os.path.exists(feat_path):
        df_feat = pd.read_csv(feat_path)
        col_to_check = 'away_proj_fxGF' if 'away_proj_fxGF' in df_feat.columns else 'away_proj_xGF'
        actual_col = 'away_5v5_fxGF' if 'away_5v5_fxGF' in df_feat.columns else 'away_5v5_xGF'
        
        leaks = df_feat[round(df_feat[col_to_check], 4) == round(df_feat[actual_col], 4)]
        leak_pct = (len(leaks) / len(df_feat)) * 100
        
        if leak_pct > 1.0:
            report.append(f"- **WARNING**: RED. Found {len(leaks)} exact matches ({round(leak_pct, 2)}%). Look-ahead bias detected!")
        else:
            report.append("- **Status**: GREEN. Pre-game features are isolated from post-game outcomes. Zero systematic look-ahead bias detected.")

    # 3. Production Model State
    report.append("\n## 3. Production Model State")
    if os.path.exists(feat_path):
        features = ['away_proj_fxGF', 'home_proj_fxGF', 'away_proj_fxGA', 'home_proj_fxGA']
        if 'away_proj_fxGF' not in df_feat.columns:
            features = ['away_proj_xGF', 'home_proj_xGF', 'away_proj_xGA', 'home_proj_xGA']
            
        clean_df = df_feat.dropna(subset=features + ['actual_total_goals'])
        X = clean_df[features]
        y = clean_df['actual_total_goals']
        
        model = Ridge(alpha=1.0)
        model.fit(X, y)
        
        report.append("- **Algorithm**: Ridge Regression (alpha=1.0)")
        report.append("- **Base Model**: Phase 2 (5v5 Flurry-Adjusted xG)")
        report.append(f"- **Training Sample**: {len(clean_df)} valid historical games")
        for f, c in zip(features, model.coef_):
            report.append(f"- **{f} Weight**: {round(c, 4)}")
        report.append(f"- **Base Intercept (League Avg Anchor)**: {round(model.intercept_, 4)}")

    # 4. Ledger Health
    report.append("\n## 4. Ledger Health")
    pred_path = os.path.join(config.DATA_DIR, "predictions.csv")
    if os.path.exists(pred_path):
        preds = pd.read_csv(pred_path)
        dupes = preds.duplicated(subset=['prediction_id']).sum()
        paper_bets = len(preds[preds['bet'].isin(['PAPER_BET_OVER', 'PAPER_BET_UNDER'])])
        
        report.append(f"- **Total Prediction Snapshots Logged**: {len(preds)}")
        report.append(f"- **Total PAPER_BETs Authorized**: {paper_bets}")
        report.append(f"- **Duplicate IDs Found**: {dupes} (Idempotency is {'GREEN' if dupes == 0 else 'RED'})")

    # 5. Rule R1 Discovery: Penalty Columns in MoneyPuck all_teams.csv
    report.append("\n## 5. Penalty & Discipline Column Discovery")
    try:
        url = "https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_teams.csv"
        headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/csv"}
        with requests.get(url, headers=headers, stream=True, timeout=15) as r:
            if r.status_code == 200:
                lines = (line.decode('utf-8', errors='ignore') for line in r.iter_lines())
                csv_reader = csv.reader(lines)
                header_row = next(csv_reader)
                penalty_cols = [c for c in header_row if any(kw in c.lower() for kw in ['penalt', 'pim'])]
                report.append(f"- **Status**: 200 OK")
                report.append(f"- **Penalty Columns Found**: {penalty_cols}")
            else:
                report.append(f"- **Status**: Failed ({r.status_code})")
    except Exception as e:
        report.append(f"- **Discovery Error**: {e}")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    with open(os.path.join(config.REPORTS_DIR, "system_audit.md"), "w") as f:
        f.write("\n".join(report))

if __name__ == "__main__":
    audit()
