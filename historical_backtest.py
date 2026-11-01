# historical_backtest.py
import pandas as pd
import numpy as np
import os
import config
from project import build_base_pmf, tilt_pmf_to_mean, get_nhl_empirical_probs

def run_backtest_analysis():
    try:
        print("Loading holdout predictions...")
        holdout = pd.read_csv(os.path.join(config.DATA_DIR, "holdout_predictions.csv"))
        feat = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
        
        # Build the baseline PMF purely from the Training Set (2021, 2022, 2023)
        train_y = feat[feat['season'].isin([2021, 2022, 2023])]['actual_total_goals'].dropna()
        base_pmf = build_base_pmf(train_y)
        
        print("Generating historical Over/Under probabilities...")
        results = []
        for _, row in holdout.iterrows():
            fair = row['model_pred']
            actual = row['actual_total_goals']
            
            pmf = tilt_pmf_to_mean(base_pmf, fair)
            o55, u55, _ = get_nhl_empirical_probs(pmf, 5.5)
            o65, u65, _ = get_nhl_empirical_probs(pmf, 6.5)
            
            results.append({
                'season': row['season'],
                'actual': actual,
                'fair': fair,
                'o55_prob': o55,
                'u55_prob': u55,
                'o65_prob': o65,
                'u65_prob': u65,
                'is_over55': 1 if actual > 5.5 else 0,
                'is_under55': 1 if actual < 5.5 else 0,
                'is_over65': 1 if actual > 6.5 else 0,
                'is_under65': 1 if actual < 6.5 else 0
            })
            
        df = pd.DataFrame(results)
        
        report = ["# Historical Backtest Deep Dive (Holdout Seasons 2024-2026)", ""]
        report.append(f"**Total Games Scored:** {len(df)}")
        report.append(f"**Overall Mean Absolute Error (MAE):** {round(np.mean(np.abs(df['fair'] - df['actual'])), 3)} goals")
        
        # Threshold Analysis: 5.5
        report.append("\n## Threshold: 5.5 Goals")
        fav_o55 = df[df['o55_prob'] > 0.50]
        fav_u55 = df[df['u55_prob'] > 0.50]
        
        o55_hit = fav_o55['is_over55'].mean() * 100 if len(fav_o55) > 0 else 0
        u55_hit = fav_u55['is_under55'].mean() * 100 if len(fav_u55) > 0 else 0
        
        report.append(f"- **When Model Favored OVER 5.5:** Hit {round(o55_hit, 1)}% of the time (Sample: {len(fav_o55)} games)")
        report.append(f"- **When Model Favored UNDER 5.5:** Hit {round(u55_hit, 1)}% of the time (Sample: {len(fav_u55)} games)")
        
        # High Confidence 5.5
        high_o55 = df[df['o55_prob'] > 0.55]
        if len(high_o55) > 0:
            h_o55_hit = high_o55['is_over55'].mean() * 100
            report.append(f"- **High Confidence OVER 5.5 (>55% prob):** Hit {round(h_o55_hit, 1)}% (Sample: {len(high_o55)} games)")
            
        # Threshold Analysis: 6.5
        report.append("\n## Threshold: 6.5 Goals")
        fav_o65 = df[df['o65_prob'] > 0.50]
        fav_u65 = df[df['u65_prob'] > 0.50]
        
        o65_hit = fav_o65['is_over65'].mean() * 100 if len(fav_o65) > 0 else 0
        u65_hit = fav_u65['is_under65'].mean() * 100 if len(fav_u65) > 0 else 0
        
        report.append(f"- **When Model Favored OVER 6.5:** Hit {round(o65_hit, 1)}% of the time (Sample: {len(fav_o65)} games)")
        report.append(f"- **When Model Favored UNDER 6.5:** Hit {round(u65_hit, 1)}% of the time (Sample: {len(fav_u65)} games)")
        
        # High Confidence 6.5
        high_u65 = df[df['u65_prob'] > 0.55]
        if len(high_u65) > 0:
            h_u65_hit = high_u65['is_under65'].mean() * 100
            report.append(f"- **High Confidence UNDER 6.5 (>55% prob):** Hit {round(h_u65_hit, 1)}% (Sample: {len(high_u65)} games)")

        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        out_path = os.path.join(config.REPORTS_DIR, "historical_backtest.md")
        with open(out_path, "w") as f:
            f.write("\n".join(report))
            
        print(f"Success! Report written to {out_path}")
        return "GREEN"
        
    except Exception as e:
        print(f"Error: {e}")
        return "RED"

if __name__ == "__main__":
    run_backtest_analysis()
