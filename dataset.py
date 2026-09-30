import pandas as pd
import requests
import os
import config
from teams import normalize_team
from io import StringIO

def build_historical_dataset():
    report = []
    try:
        url = "https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_teams.csv"
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept": "text/csv,application/csv"
        }
        
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Load into pandas
        df = pd.read_csv(StringIO(response.text))
        
        # 1. ACTUAL GOALS (Target Definition: Reg + OT, no shootout)
        # MoneyPuck 'goalsFor' in situation=='all' inherently excludes shootouts
        df_all = df[df['situation'] == 'all'].copy()
        
        # Normalize teams
        df_all['team'] = df_all['team'].apply(normalize_team)
        df_all['opposingTeam'] = df_all['opposingTeam'].apply(normalize_team)
        
        # Split into Home and Away
        home_all = df_all[df_all['home_or_away'] == 'HOME'].set_index('gameId')
        away_all = df_all[df_all['home_or_away'] == 'AWAY'].set_index('gameId')
        
        # 2. 5v5 METRICS (For Feature Engineering)
        df_5v5 = df[df['situation'] == '5on5'].copy()
        df_5v5['team'] = df_5v5['team'].apply(normalize_team)
        home_5v5 = df_5v5[df_5v5['home_or_away'] == 'HOME'].set_index('gameId')
        away_5v5 = df_5v5[df_5v5['home_or_away'] == 'AWAY'].set_index('gameId')
        
        # Combine into game log
        games = pd.DataFrame(index=home_all.index)
        games['season'] = home_all['season']
        games['game_date'] = pd.to_datetime(home_all['gameDate'].astype(str), format='%Y%m%d').dt.strftime('%Y-%m-%d')
        
        games['away_team'] = away_all['team']
        games['home_team'] = home_all['team']
        
        # Targets
        games['away_goals'] = away_all['goalsFor']
        games['home_goals'] = home_all['goalsFor']
        games['actual_total_goals'] = games['away_goals'] + games['home_goals']
        
        # 5v5 Features
        games['away_5v5_xGF'] = away_5v5['xGoalsFor']
        games['home_5v5_xGF'] = home_5v5['xGoalsFor']
        
        games = games.dropna(subset=['actual_total_goals', 'away_5v5_xGF', 'home_5v5_xGF'])
        games = games.sort_values('game_date').reset_index()
        
        # Drop games where both teams are the same or other data corruption
        games = games[games['away_team'] != games['home_team']]
        
        os.makedirs(config.DATA_DIR, exist_ok=True)
        out_path = os.path.join(config.DATA_DIR, "historical_games.csv")
        games.to_csv(out_path, index=False)
        
        return {
            "status": "GREEN",
            "row_count": len(games),
            "seasons": games['season'].unique().tolist(),
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "row_count": 0, "seasons": [], "error": str(e)}

if __name__ == "__main__":
    res = build_historical_dataset()
    print(res)
