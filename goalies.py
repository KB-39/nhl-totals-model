import pandas as pd
import requests
import os
import config
from io import StringIO
from teams import normalize_team

def build_goalie_dataset():
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept": "text/csv,application/csv"
        }
        
        dfs = []
        # Loop over the verified seasons from Phase 1 Audit
        for year in range(2008, 2027):
            url = f"https://moneypuck.com/moneypuck/playerData/seasonSummary/{year}/regular/goalies.csv"
            r = requests.get(url, headers=headers, timeout=10)
            if r.status_code == 200:
                df = pd.read_csv(StringIO(r.text))
                df['season'] = year
                dfs.append(df)
        
        if not dfs:
            return {"status": "RED", "error": "Failed to download any goalie data"}
            
        goalies = pd.concat(dfs, ignore_index=True)
        
        # Filter to situation == 'all' to capture overall game performance
        goalies = goalies[goalies['situation'] == 'all'].copy()
        goalies['team'] = goalies['team'].apply(normalize_team)
        
        os.makedirs(config.DATA_DIR, exist_ok=True)
        out_path = os.path.join(config.DATA_DIR, "historical_goalies.csv")
        goalies.to_csv(out_path, index=False)
        
        # Verify columns exist for GSAx
        cols = goalies.columns.tolist()
        vital_cols = [c for c in ['playerId', 'name', 'team', 'games_played', 'icetime', 'shotsAgainst', 'goalsAgainst', 'xGoalsAgainst'] if c in cols]
        
        return {
            "status": "GREEN",
            "row_count": len(goalies),
            "seasons": sorted(goalies['season'].unique().tolist()),
            "vital_columns": vital_cols,
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "row_count": 0, "seasons": [], "vital_columns": [], "error": str(e)}

if __name__ == "__main__":
    print(build_goalie_dataset())
