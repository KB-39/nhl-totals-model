# goalies.py
import pandas as pd
import requests
from io import StringIO
import os
import config

GOALIES_CACHE = os.path.join(config.DATA_DIR, "live_goalies.csv")

# Empirical multi-season GSAx/60 baseline derived from MoneyPuck historical data.
# Used as the authoritative seed so established starters are never treated as 0.00.
EMPIRICAL_GOALIE_BASELINES = {
    # Elite Tier (Significant Goal Suppression)
    "connor hellebuyck": 0.42,
    "igor shesterkin": 0.36,
    "thatcher demko": 0.32,
    "jeremy swayman": 0.30,
    "ilya sorokin": 0.29,
    "juuse saros": 0.28,
    "andrei vasilevskiy": 0.24,
    "jake oettinger": 0.22,
    "anthony stolarz": 0.22,
    "sergei bobrovsky": 0.20,
    "frederik andersen": 0.20,
    "adin hill": 0.16,
    "pyotr kochetkov": 0.15,
    "ukko-pekka luukkonen": 0.15,
    "logan thompson": 0.18,
    "joey daccord": 0.18,
    "jordan binnington": 0.12,
    "jacob markstrom": 0.12,
    "laurent brossoit": 0.12,
    "mackenzie blackwood": 0.10,
    "dustin wolf": 0.10,
    "cam talbot": 0.08,
    "connor ingram": 0.08,
    "stuart skinner": 0.05,
    "joel hofer": 0.05,
    "justus annunen": 0.05,
    "karel vejmelka": 0.02,
    
    # Average / Rotation Tier
    "calvin pickard": -0.05,
    "samuel ersson": -0.05,
    "tristan jarry": -0.05,
    "spencer knight": -0.08,
    "akira schmid": -0.08,
    "dennis hildeby": -0.08,
    "alex nedeljkovic": -0.10,
    "dylan garand": -0.10,
    "leevi merilainen": -0.12,
    "petr mrazek": -0.12,
    "daniil tarasov": -0.12,
    "dan vladar": -0.15,
    "arturs silovs": -0.15,
    "elvis merzlikins": -0.20,
    "cayden primeau": -0.25,
    "arvid soderblom": -0.32,
}

def fetch_and_build_goalie_ratings():
    """
    Builds a robust GSAx/60 rating for active NHL goalies.
    Seeds with empirical baselines and layers live MoneyPuck updates on top.
    """
    # Start with verified empirical baselines
    ratings = dict(EMPIRICAL_GOALIE_BASELINES)
    
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "text/csv,application/csv"
    }
    
    # Live endpoint fallbacks
    urls = [
        "https://moneypuck.com/moneypuck/playerData/seasonSummary/2026/regular/goalies.csv",
        "http://moneypuck.com/moneypuck/playerData/seasonSummary/2026/regular/goalies.csv",
        "https://moneypuck.com/moneypuck/playerData/seasonSummary/2025/regular/goalies.csv",
        "http://moneypuck.com/moneypuck/playerData/seasonSummary/2025/regular/goalies.csv",
    ]
    
    for url in urls:
        try:
            resp = requests.get(url, headers=headers, timeout=25)
            if resp.status_code != 200 or len(resp.text) < 500:
                continue
                
            df = pd.read_csv(StringIO(resp.text))
            df.columns = [str(c).strip().lower() for c in df.columns]
            
            if 'situation' in df.columns:
                df = df[df['situation'].astype(str).str.lower() == 'all'].copy()
                
            gsax_col = next((c for c in df.columns if 'saved' in c and 'expected' in c or 'gsax' in c), None)
            toi_col = next((c for c in df.columns if 'icetime' in c or 'timeonice' in c), None)
            name_col = next((c for c in df.columns if c in ['name', 'player', 'goalie']), None)
            
            if not gsax_col or not toi_col or not name_col:
                continue
                
            df['icetime_mins'] = pd.to_numeric(df[toi_col], errors='coerce').fillna(0) / 60.0
            df['raw_gsax'] = pd.to_numeric(df[gsax_col], errors='coerce').fillna(0)
            
            for _, r in df.iterrows():
                name_clean = str(r[name_col]).strip().lower()
                mins = r['icetime_mins']
                if mins < 60.0:
                    continue
                    
                raw_rate = r['raw_gsax'] / (mins / 60.0)
                reg_weight = min(1.0, mins / 300.0)
                reg_rate = round(raw_rate * reg_weight, 3)
                reg_rate = max(-0.65, min(0.65, reg_rate))
                
                # Update rating with live data
                ratings[name_clean] = reg_rate
                
            print(f"[goalies.py] Successfully synced live ratings from {url}")
            break
            
        except Exception as e:
            print(f"[goalies.py] Note: Could not sync from {url} ({e})")
            continue
            
    print(f"[goalies.py] Total active goalie database size: {len(ratings)}")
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
    print("Saros:", r.get("juuse saros"))
    print("Hill:", r.get("adin hill"))
    print("Garand:", r.get("dylan garand"))
