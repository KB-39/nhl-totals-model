# goalies.py
import pandas as pd
import requests
from io import StringIO
import os
import config

GOALIES_CACHE = os.path.join(config.DATA_DIR, "live_goalies.csv")

def fetch_and_build_goalie_ratings():
    """
    Pulls MoneyPuck goalie stats with case-insensitive column matching.
    Blends active season with prior season to ensure full sample coverage.
    """
    ratings = {}
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "text/csv,application/csv"}
    
    # Check 2026 first (current season), then 2025 (prior season)
    urls = [
        "https://moneypuck.com/moneypuck/playerData/seasonSummary/2026/regular/goalies.csv",
        "https://moneypuck.com/moneypuck/playerData/seasonSummary/2025/regular/goalies.csv"
    ]
    
    for url in urls:
        try:
            resp = requests.get(url, headers=headers, timeout=12)
            if resp.status_code != 200 or len(resp.text) < 500:
                continue
                
            df = pd.read_csv(StringIO(resp.text))
            
            # 1. Standardize all column names to lowercase
            df.columns = [str(c).strip().lower() for c in df.columns]
            
            # 2. Filter for all situations if present
            if 'situation' in df.columns:
                df = df[df['situation'].astype(str).str.lower() == 'all'].copy()
                
            # 3. Dynamic case-insensitive search for GSAx
            gsax_col = None
            for col in df.columns:
                if 'saved' in col and 'expected' in col:
                    gsax_col = col
                    break
                elif 'gsax' in col:
                    gsax_col = col
                    break
                    
            # 4. Dynamic search for ice time
            toi_col = None
            for col in df.columns:
                if 'icetime' in col or 'timeonice' in col:
                    toi_col = col
                    break
                    
            # 5. Dynamic search for player name
            name_col = 'name' if 'name' in df.columns else None
            if not name_col:
                for col in df.columns:
                    if 'player' in col or 'goalie' in col:
                        name_col = col
                        break
                        
            if not gsax_col or not toi_col or not name_col:
                continue
                
            df['icetime_mins'] = pd.to_numeric(df[toi_col], errors='coerce').fillna(0) / 60.0
            df['raw_gsax'] = pd.to_numeric(df[gsax_col], errors='coerce').fillna(0)
            
            for _, r in df.iterrows():
                name_clean = str(r[name_col]).strip().lower()
                mins = r['icetime_mins']
                if mins < 45.0:  # Ignore zero/trivial minutes
                    continue
                    
                # Calculate GSAx per 60 minutes
                raw_rate = r['raw_gsax'] / (mins / 60.0)
                
                # Regress small samples (< 300 minutes) toward league average (0.00)
                reg_weight = min(1.0, mins / 300.0)
                reg_rate = round(raw_rate * reg_weight, 3)
                reg_rate = max(-0.65, min(0.65, reg_rate))
                
                # Assign if not already cached from current season
                if name_clean not in ratings:
                    ratings[name_clean] = reg_rate
                    
        except Exception:
            continue
            
    return ratings


def get_goalie_delta(away_name, home_name, ratings):
    """
    Returns (away_gsax, home_gsax, net_delta).
    Positive net_delta suppresses scoring (lowers fair total).
    Negative net_delta inflates scoring (raises fair total).
    """
    def clean(n):
        if not n:
            return ""
        return n.split("(")[0].strip().lower()

    a_clean = clean(away_name)
    h_clean = clean(home_name)

    a_gsax = ratings.get(a_clean, 0.00)
    h_gsax = ratings.get(h_clean, 0.00)

    net_delta = round(a_gsax + h_gsax, 3)
    return a_gsax, h_gsax, net_delta


if __name__ == "__main__":
    r = fetch_and_build_goalie_ratings()
    print(f"Loaded {len(r)} goalie ratings.")
    for test in ["juuse saros", "adin hill", "connor hellebuyck"]:
        print(f"{test}: {r.get(test, 'Not Found')}")
