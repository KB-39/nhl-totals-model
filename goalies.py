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
        goalies = goalies[goalies['situation'] == 'all'].copy()
        goalies['team'] = goalies['team'].apply(normalize_team)
        
        os.makedirs(config.DATA_DIR, exist_ok=True)
        out_path = os.path.join(config.DATA_DIR, "historical_goalies.csv")
        goalies.to_csv(out_path, index=False)
        
        # DISCOVERY: Find exactly what MoneyPuck named their stats
        cols = goalies.columns.tolist()
        stat_cols = [c for c in cols if any(x in c.lower() for x in ['goal', 'save', 'shot', 'xg'])]
        
        return {
            "status": "GREEN",
            "row_count": len(goalies),
            "stat_columns": stat_cols,
            "error": ""
        }
    except Exception as e:
        return {"status": "RED", "row_count": 0, "stat_columns": [], "error": str(e)}

if __name__ == "__main__":
    print(build_goalie_dataset())
