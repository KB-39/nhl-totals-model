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
            
            # Helper to check if both netminders are verified
            def is_fully_confirmed(r):
                a_stat = str(r['away_goalie']).upper()
                h_stat = str(r['home_goalie']).upper()
                a_ok = 'CONFIRMED' in a_stat or 'PROJECTED' in a_stat
                h_ok = 'CONFIRMED' in h_stat or 'PROJECTED' in h_stat
                return a_ok and h_ok

            df['both_confirmed'] = df.apply(is_fully_confirmed, axis=1)

            # --- 1. GOALIE MATCHUP & DELTA IMPACT TABLE ---
            report.append("## 🥅 GOALIE MATCHUP & IMPACT BREAKDOWN")
            report.append("| Matchup | Away Goalie (GSAx/60) | Home Goalie (GSAx/60) | Net Impact | Base xG Total | Active Goalie Total | Status |")
            report.append("|:---|:---|:---|:---:|:---:|:---:|:---:|")
            
            for _, r in df.iterrows():
                a_gsax = r.get('away_gsax', 0.0)
                h_gsax = r.get('home_gsax', 0.0)
                net_delta = r.get('net_goalie_delta', 0.0)
                xg_fair = r['fair_total']
                g_fair = r.get('fair_total_goalie', xg_fair)
                
                a_str = f"{r['away_goalie']} ({a_gsax:+.2f})"
                h_str = f"{r['home_goalie']} ({h_gsax:+.2f})"
                delta_str = f"{-net_delta:+.2f} goals" if net_delta != 0 else "0.00"
                status_icon = "🔒 VERIFIED" if r['both_confirmed'] else "⏳ UNCONFIRMED"
                
                report.append(f"| **{r['away']} @ {r['home']}** | {a_str} | {h_str} | {delta_str} | {xg_fair} | **{g_fair}** | {status_icon} |")

            # --- 2. GOALIE TRAP & SHIFT ALERTS ---
            report.append("\n## 🚨 GOALIE TRAP & IMPACT ALERTS")
            trap_alerts = []
            
            for _, r in df.iterrows():
                net_delta = r.get('net_goalie_delta', 0.0)
                xg_fair = r['fair_total']
                g_fair = r.get('fair_total_goalie', xg_fair)
                
                # Only alert if netminders are verified!
                if r['both_confirmed']:
                    if r['over_55_pct'] > 0.55 and net_delta >= 0.35:
                        trap_alerts.append(
                            f"- 🛑 **CONFIRMED OVER TRAP: {r['away']} @ {r['home']}**\n"
                            f"  - *Base xG likes Over 5.5 ({round(r['over_55_pct']*100, 1)}%)*, but verified netminders suppress **-{net_delta:+.2f} goals**.\n"
                            f"  - Total drops from **{xg_fair}** $\\rightarrow$ **{g_fair}** *(Over 5.5 drops to {round(r.get('over_55_goalie_pct', 0)*100, 1)}%)*.\n"
                        )
                    elif r['under_65_pct'] > 0.55 and net_delta <= -0.35:
                        trap_alerts.append(
                            f"- 🛑 **CONFIRMED UNDER VULNERABILITY: {r['away']} @ {r['home']}**\n"
                            f"  - *Base xG likes Under 6.5 ({round(r['under_65_pct']*100, 1)}%)*, but backups leak **+{abs(net_delta):+.2f} extra goals**.\n"
                            f"  - Total jumps from **{xg_fair}** $\\rightarrow$ **{g_fair}** *(Under 6.5 drops to {round(r.get('under_65_goalie_pct', 0)*100, 1)}%)*.\n"
                        )
                    elif r['over_55_pct'] > 0.55 and net_delta <= -0.25:
                        trap_alerts.append(
                            f"- 🔥 **CONFIRMED GREEN LIGHT OVER: {r['away']} @ {r['home']}**\n"
                            f"  - High chance-creation boosted by backup netminders (+{abs(net_delta):+.2f} goals).\n"
                            f"  - Active Total: **{g_fair}** | Goalie Over 5.5: **{round(r.get('over_55_goalie_pct', 0)*100, 1)}%**\n"
                        )
                    
            if trap_alerts:
                report.extend(trap_alerts)
            else:
                report.append("*No extreme goalie traps detected among confirmed starters.*")

            # --- 3. VERIFIED GOALIE SIGNALS (BOTH CONFIRMED) ---
            report.append("\n## 🔒 VERIFIED SIGNALS (Both Starters Confirmed by Beat Writers)")
            conf_df = df[df['both_confirmed']].copy()
            
            c_o55 = conf_df[conf_df.get('over_55_goalie_pct', conf_df['over_55_pct']) > 0.55]
            c_u65 = conf_df[conf_df.get('under_65_goalie_pct', conf_df['under_65_pct']) > 0.55]
            
            if c_o55.empty and c_u65.empty:
                report.append("*No games currently have both starters confirmed. Check back closer to puck drop.*")
            else:
                for _, r in c_o55.iterrows():
                    pct = round(r.get('over_55_goalie_pct', r['over_55_pct']) * 100, 1)
                    report.append(f"- 📈 **OVER 5.5:** **{r['away']} @ {r['home']}** | Active Total: **{r.get('fair_total_goalie', r['fair_total'])}** | Over 5.5: **{pct}%**")
                for _, r in c_u65.iterrows():
                    pct = round(r.get('under_65_goalie_pct', r['under_65_pct']) * 100, 1)
                    report.append(f"- 📉 **UNDER 6.5:** **{r['away']} @ {r['home']}** | Active Total: **{r.get('fair_total_goalie', r['fair_total'])}** | Under 6.5: **{pct}%**")

            # --- 4. PRELIMINARY SIGNALS (PENDING CONFIRMATION) ---
            report.append("\n## ⏳ PRELIMINARY SIGNALS (Starters Unconfirmed / Pending Afternoon News)")
            report.append("*These signals are based on pure team xG. Wait for morning skate/warmup confirmation before trusting.*")
            unconf_df = df[~df['both_confirmed']].copy()
            
            p_o55 = unconf_df[unconf_df['over_55_pct'] > 0.55]
            p_u65 = unconf_df[unconf_df['under_65_pct'] > 0.55]
            
            for _, r in p_o55.iterrows():
                report.append(f"- 📈 *Over 5.5 Lean:* **{r['away']} @ {r['home']}** | Base xG: {r['fair_total']} ({round(r['over_55_pct']*100, 1)}%) | Goalies: {r['away_goalie']} vs {r['home_goalie']}")
            for _, r in p_u65.iterrows():
                report.append(f"- 📉 *Under 6.5 Lean:* **{r['away']} @ {r['home']}** | Base xG: {r['fair_total']} ({round(r['under_65_pct']*100, 1)}%) | Goalies: {r['away_goalie']} vs {r['home_goalie']}")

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
