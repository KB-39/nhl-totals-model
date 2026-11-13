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
            
        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime('%Y-%m-%d')
        
        df = df[df['date'] == today].copy()
        
        if df.empty:
            report = f"# Daily Statistical Signals\n\n*No games scheduled for {today}.*\n"
        else:
            report = [
                f"# Daily Statistical Signals: {today}",
                f"*Generated at: {config.get_utc_timestamp()}*",
                "\n*Dual-Engine Active: Tracking Pure xG Baseline and Active Goalie-Adjusted Delta.*",
                "\n---\n"
            ]
            
            # --- 1. GOALIE MATCHUP & DELTA IMPACT TABLE ---
            report.append("## 🥅 GOALIE MATCHUP & IMPACT BREAKDOWN")
            report.append("| Matchup | Away Goalie (GSAx/60) | Home Goalie (GSAx/60) | Net Impact | Base xG Total | Active Goalie Total |")
            report.append("|:---|:---|:---|:---:|:---:|:---:|")
            
            for _, r in df.iterrows():
                a_gsax = r.get('away_gsax', 0.0)
                h_gsax = r.get('home_gsax', 0.0)
                net_delta = r.get('net_goalie_delta', 0.0)
                xg_fair = r['fair_total']
                g_fair = r.get('fair_total_goalie', xg_fair)
                
                a_str = f"{r['away_goalie']} ({a_gsax:+.2f})"
                h_str = f"{r['home_goalie']} ({h_gsax:+.2f})"
                delta_str = f"{-net_delta:+.2f} goals" if net_delta != 0 else "0.00"
                
                report.append(f"| **{r['away']} @ {r['home']}** | {a_str} | {h_str} | {delta_str} | {xg_fair} | **{g_fair}** |")

            # --- 2. GOALIE TRAP & SHIFT ALERTS ---
            report.append("\n## 🚨 GOALIE TRAP & IMPACT ALERTS")
            trap_alerts = []
            
            for _, r in df.iterrows():
                net_delta = r.get('net_goalie_delta', 0.0)
                xg_fair = r['fair_total']
                g_fair = r.get('fair_total_goalie', xg_fair)
                
                # Trap Alert 1: Elite Goalie Suppression on an Over
                if r['over_55_pct'] > 0.55 and net_delta >= 0.35:
                    trap_alerts.append(
                        f"- 🛑 **OVER TRAP ALERT: {r['away']} @ {r['home']}**\n"
                        f"  - *Base xG likes Over 5.5 ({round(r['over_55_pct']*100, 1)}%)*, but confirmed netminders provide **-{net_delta:+.2f} goal suppression**.\n"
                        f"  - Goalie-Adjusted Total drops from **{xg_fair}** $\\rightarrow$ **{g_fair}** *(Over 5.5 drops to {round(r.get('over_55_goalie_pct', 0)*100, 1)}%)*.\n"
                    )
                # Trap Alert 2: Leaky Backup threatening an Under
                elif r['under_65_pct'] > 0.55 and net_delta <= -0.35:
                    trap_alerts.append(
                        f"- 🛑 **UNDER VULNERABILITY ALERT: {r['away']} @ {r['home']}**\n"
                        f"  - *Base xG likes Under 6.5 ({round(r['under_65_pct']*100, 1)}%)*, but confirmed backups leak **+{abs(net_delta):+.2f} extra goals**.\n"
                        f"  - Goalie-Adjusted Total jumps from **{xg_fair}** $\\rightarrow$ **{g_fair}** *(Under 6.5 drops to {round(r.get('under_65_goalie_pct', 0)*100, 1)}%)*.\n"
                    )
                # Green Light Alert: Backups boost an Over
                elif r['over_55_pct'] > 0.55 and net_delta <= -0.25:
                    trap_alerts.append(
                        f"- 🔥 **GREEN LIGHT OVER BOOST: {r['away']} @ {r['home']}**\n"
                        f"  - High chance-creation environment boosted by backup goaltending (+{abs(net_delta):+.2f} goals).\n"
                        f"  - Adjusted Total: **{g_fair}** | Goalie Over 5.5: **{round(r.get('over_55_goalie_pct', 0)*100, 1)}%**\n"
                    )
                    
            if trap_alerts:
                report.extend(trap_alerts)
            else:
                report.append("*No extreme goalie traps detected today (netminders tracking near league average).*")

            # --- 3. GOALIE-ADJUSTED HIGH CONFIDENCE OVERS ---
            report.append("\n## 📈 GOALIE-CONFIRMED OVER 5.5 (>55% Probability)")
            g_o55 = df[df.get('over_55_goalie_pct', df['over_55_pct']) > 0.55]
            if g_o55.empty:
                report.append("*None today.*")
            else:
                for _, r in g_o55.iterrows():
                    pct = round(r.get('over_55_goalie_pct', r['over_55_pct']) * 100, 1)
                    report.append(f"- **{r['away']} @ {r['home']}** | Active Total: **{r.get('fair_total_goalie', r['fair_total'])}** | Over 5.5: **{pct}%**")

            # --- 4. GOALIE-ADJUSTED HIGH CONFIDENCE UNDERS ---
            report.append("\n## 📉 GOALIE-CONFIRMED UNDER 6.5 (>55% Probability)")
            g_u65 = df[df.get('under_65_goalie_pct', df['under_65_pct']) > 0.55]
            if g_u65.empty:
                report.append("*None today.*")
            else:
                for _, r in g_u65.iterrows():
                    pct = round(r.get('under_65_goalie_pct', r['under_65_pct']) * 100, 1)
                    report.append(f"- **{r['away']} @ {r['home']}** | Active Total: **{r.get('fair_total_goalie', r['fair_total'])}** | Under 6.5: **{pct}%**")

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
