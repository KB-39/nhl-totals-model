import pandas as pd
import os
import config

def run_rankings():
    try:
        df = pd.read_csv(os.path.join(config.DATA_DIR, "model_features.csv"))
        df['game_date'] = pd.to_datetime(df['game_date'])
        
        latest_stats = []
        teams = pd.concat([df['away_team'], df['home_team']]).unique()
        
        for t in teams:
            team_games = df[(df['away_team'] == t) | (df['home_team'] == t)].sort_values('game_date')
            if team_games.empty: continue
            last_game = team_games.iloc[-1]
            
            if last_game['away_team'] == t:
                xgf = last_game['away_proj_xGF']
                xga = last_game['away_proj_xGA']
            else:
                xgf = last_game['home_proj_xGF']
                xga = last_game['home_proj_xGA']
                
            net_rating = xgf - xga
            latest_stats.append({
                "Team": t,
                "Offense (xGF)": round(xgf, 3),
                "Defense (xGA)": round(xga, 3),
                "Net Rating": round(net_rating, 3)
            })
            
        rank_df = pd.DataFrame(latest_stats).sort_values('Net Rating', ascending=False).reset_index(drop=True)
        
        report = ["# CURRENT NHL TEAM POWER RATINGS", ""]
        report.append(f"*Last Updated: {config.get_utc_timestamp()}*")
        report.append("")
        report.append("| Rank | Team | Offense (Proj xGF) | Defense (Proj xGA) | Net Rating |")
        report.append("|:---:|:---|:---:|:---:|:---:|")
        
        for idx, row in rank_df.iterrows():
            report.append(f"| {idx+1} | **{row['Team']}** | {row['Offense (xGF)']} | {row['Defense (xGA)']} | {row['Net Rating']} |")
            
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        with open(os.path.join(config.REPORTS_DIR, "team_ratings.md"), "w") as f:
            f.write("\n".join(report))
            
        return "GREEN"
    except Exception as e:
        return f"RED: {e}"

if __name__ == "__main__":
    print(run_rankings())
