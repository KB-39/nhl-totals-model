import pandas as pd
import requests
import os
import config
from teams import normalize_team
from io import StringIO

def build_historical_dataset():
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
        
        # FILTER TO REGULAR SEASON ONLY
        # NHL Game ID format: 2023020001 (Digits 5 & 6 are '02' for regular season)
        df = df[df['gameId'].astype(str).str[4:6] == '02'].copy()
        
        # 1. ACTUAL GOALS (Target Definition: Reg + OT, no shootout)
        df_all = df[df['situation'] == 'all'].copy()
        df_all['team'] = df_all['team'].apply(normalize_team)
        
        # Drop duplicates before setting index to prevent reindexing errors
        home_all = df_all[df_all['home_or_away'] == 'HOME'].drop_duplicates(subset=['gameId']).set_index('gameId')
        away_all = df_all[df_all['home_or_away'] == 'AWAY'].drop_duplicates(subset=['gameId']).set_index('gameId')
        
        # 2. 5v5 METRICS (For Feature Engineering)
        df_5v5 = df[df['situation'] == '5on5'].copy()
        df_5v5['team'] = df_5v5['team'].apply(normalize_team)
        home_5v5 = df_5v5[df_5v5['home_or_away'] == 'HOME'].drop_duplicates(subset=['gameId']).set_index('gameId')
        away_5v5 = df_5v5[df_5v5['home_or_away'] == 'AWAY'].drop_duplicates(subset=['gameId']).set_index('gameId')
        
        # Combine into game log using strictly matching gameIds
        valid_idx = home_all.index.intersection(away_all.index).intersection(home_5v5.index).intersection(away_5v5.index)
        
        games = pd.DataFrame(index=valid_idx)
        games['season'] = home_all.loc[valid_idx, 'season']
        games['game_date'] = pd.to_datetime(home_all.loc[valid_idx, 'gameDate'].astype(str), format='%Y%m%d').dt.strftime('%Y-%m-%d')
        
        games['away_team'] = away_all.loc[valid_idx, 'team']
        games['home_team'] = home_all.loc[valid_idx, 'team']
        
        # Targets
        games['away_goals'] = away_all.loc[valid_idx, 'goalsFor']
        games['home_goals'] = home_all.loc[valid_idx, 'goalsFor']
        games['actual_total_goals'] = games['away_goals'] + games['home_goals']
        
        # 5v5 Features
        games['away_5v5_xGF'] = away_5v5.loc[valid_idx, 'xGoalsFor']
        games['home_5v5_xGF'] = home_5v5.loc[valid_idx, 'xGoalsFor']
        games['away_5v5_xGA'] = away_5v5.loc[valid_idx, 'xGoalsAgainst']
        games['home_5v5_xGA'] = home_5v5.loc[valid_idx, 'xGoalsAgainst']
        
        # Cleanup
        games = games.dropna(subset=['actual_total_goals', 'away_5v5_xGF', 'home_5v5_xGF'])
        games = games.sort_values('game_date').reset_index()
        
        # Drop corrupted rows where teams are exactly the same
        games = games[games['away_team'] != games['home_team']]
        
        os.makedirs(config.DATA_DIR, exist_ok=True)
        out_path = os.path.join(config.DATA_DIR, "historical_games.csv")
        games.to_csv(out_path, index=False)
        
        return {
            "status": "GREEN",
            "row_count": len(games),
            "seasons": sorted(games['season'].unique().tolist()),
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "row_count": 0, "seasons": [], "error": str(e)}

if __name__ == "__main__":
    res = build_historical_dataset()
    print(res)
