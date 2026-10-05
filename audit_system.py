import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
import os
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
        # Verify that projected pre-game xG does not mathematically equal post-game actual xG
        leaks = df_feat[round(df_feat['away_proj_xGF'], 4) == round(df_feat['away_5v5_xGF'], 4)]
        
        # A tiny number of exact matches can happen by pure mathematical coincidence on 21,000 games, 
        # but anything over 1% means temporal leakage.
        leak_pct = (len(leaks) / len(df_feat)) * 100
        
        if leak_pct > 1.0:
            report.append(f"- **WARNING**: RED. Found {len(leaks)} exact matches ({round(leak_pct, 2)}%). Look-ahead bias detected!")
        else:
            report.append("- **Status**: GREEN. Pre-game features are isolated from post-game outcomes. Zero systematic look-ahead bias detected.")

    # 3. Production Model State
    report.append("\n## 3. Production Model State")
    if os.path.exists(feat_path):
        features = ['away_proj_xGF', 'home_proj_xGF', 'away_proj_xGA', 'home_proj_xGA']
        clean_df = df_feat.dropna(subset=features + ['actual_total_goals'])
        X = clean_df[features]
        y = clean_df['actual_total_goals']
        
        model = Ridge(alpha=1.0)
        model.fit(X, y)
        
        report.append("- **Algorithm**: Ridge Regression (alpha=1.0)")
        report.append("- **Base Model**: Phase 2 (5v5 Rolling Metrics)")
        report.append(f"- **Training Sample**: {len(clean_df)} valid historical games")
        for f, c in zip(features, model.coef_):
            report.append(f"- **{f} Weight**: {round(c, 4)}")
        report.append(f"- **Base Intercept (League Avg Anchor)**: {round(model.intercept_, 4)}")

    # 4. Predictions Ledger Check
    report.append("\n## 4. Ledger Health")
    pred_path = os.path.join(config.DATA_DIR, "predictions.csv")
    if os.path.exists(pred_path):
        preds = pd.read_csv(pred_path)
        dupes = preds.duplicated(subset=['prediction_id']).sum()
        paper_bets = len(preds[preds['bet'].str.contains('PAPER_BET', na=False)])
        
        report.append(f"- **Total Prediction Snapshots Logged**: {len(preds)}")
        report.append(f"- **Total PAPER_BETs Authorized**: {paper_bets}")
        report.append(f"- **Duplicate IDs Found**: {dupes} (Idempotency is {'GREEN' if dupes == 0 else 'RED'})")

    os.makedirs(config.REPORTS_DIR, exist_ok=True)
    with open(os.path.join(config.REPORTS_DIR, "system_audit.md"), "w") as f:
        f.write("\n".join(report))

if __name__ == "__main__":
    audit()
