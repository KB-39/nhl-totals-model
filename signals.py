# signals.py
import pandas as pd
import os
import config
from datetime import datetime, timezone, timedelta

def generate_signals_report():
    try:
        proj_path = os.path.join(config.DATA_DIR, "projections.csv")
        if not os.path.exists(proj_path):
            return {"status": "YELLOW", "error": "No projections.csv found."}
            
        df = pd.read_csv(proj_path)
        if df.empty:
            return {"status": "YELLOW", "error": "projections.csv is empty."}
            
        # Get today's date (US time)
        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime('%Y-%m-%d')
        
        # Filter to only show games for the current projection day
        df = df[df['date'] == today].copy()
        
        if df.empty:
            report = f"# Daily Statistical Signals\n\n*No games scheduled for {today}.*\n"
        else:
            report = [
                f"# Daily Statistical Signals: {today}",
                f"*Generated at: {config.get_utc_timestamp()}*",
                "\n*Note: This report filters raw mathematical projections based on historical backtest thresholds. It assumes league-average goaltending.*",
                "\n---\n"
            ]
            
            # 1. DOUBLE SIGNALS (The Extremes)
            report.append("## 🚨 DOUBLE SIGNALS (Extreme Math)")
            heavy_overs = df[(df['over_55_pct'] > 0.60) & (df['over_65_pct'] > 0.50)]
            heavy_unders = df[(df['under_55_pct'] > 0.50) & (df['under_65_pct'] > 0.60)]
            
            if heavy_overs.empty and heavy_unders.empty:
                report.append("*None today.*")
            else:
                for _, r in heavy_overs.iterrows():
                    report.append(f"### 🔥 HIGH SCORING ENVIRONMENT: {r['away']} @ {r['home']}")
                    report.append(f"- **Fair Total:** {r['fair_total']}")
                    report.append(f"- **Over 5.5:** {round(r['over_55_pct']*100, 1)}% | **Over 6.5:** {round(r['over_65_pct']*100, 1)}%")
                    report.append(f"- **Goalies:** {r['away_goalie']} vs {r['home_goalie']}")
                    
                for _, r in heavy_unders.iterrows():
                    report.append(f"### 🧊 LOW SCORING ENVIRONMENT: {r['away']} @ {r['home']}")
                    report.append(f"- **Fair Total:** {r['fair_total']}")
                    report.append(f"- **Under 5.5:** {round(r['under_55_pct']*100, 1)}% | **Under 6.5:** {round(r['under_65_pct']*100, 1)}%")
                    report.append(f"- **Goalies:** {r['away_goalie']} vs {r['home_goalie']}")

            # 2. HIGH CONFIDENCE 5.5 (>55%)
            report.append("\n## 📈 HIGH CONFIDENCE OVER 5.5 (>55% Historical Hit Rate)")
            o55 = df[(df['over_55_pct'] > 0.55) & ~((df['over_55_pct'] > 0.60) & (df['over_65_pct'] > 0.50))]
            if o55.empty:
                report.append("*None today.*")
            else:
                for _, r in o55.iterrows():
                    report.append(f"- **{r['away']} @ {r['home']}** | Fair: {r['fair_total']} | Over 5.5: **{round(r['over_55_pct']*100, 1)}%**")
                    report.append(f"  - *Goalies:* {r['away_goalie']} vs {r['home_goalie']}")
                    
            # 3. HIGH CONFIDENCE 6.5 (>55%)
            report.append("\n## 📉 HIGH CONFIDENCE UNDER 6.5 (>55% Historical Hit Rate)")
            u65 = df[(df['under_65_pct'] > 0.55) & ~((df['under_55_pct'] > 0.50) & (df['under_65_pct'] > 0.60))]
            if u65.empty:
                report.append("*None today.*")
            else:
                for _, r in u65.iterrows():
                    report.append(f"- **{r['away']} @ {r['home']}** | Fair: {r['fair_total']} | Under 6.5: **{round(r['under_65_pct']*100, 1)}%**")
                    report.append(f"  - *Goalies:* {r['away_goalie']} vs {r['home_goalie']}")
            
            report = "\n".join(report)

        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        out_path = os.path.join(config.REPORTS_DIR, "daily_signals.md")
        with open(out_path, "w") as f:
            f.write(report)
            
        return {"status": "GREEN", "error": ""}
        
    except Exception as e:
        return {"status": "RED", "error": str(e)}

if __name__ == "__main__":
    print(generate_signals_report())
