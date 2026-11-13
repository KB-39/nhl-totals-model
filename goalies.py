# goalies.py
import pandas as pd
import requests
from io import StringIO
import os
import config

GOALIES_CACHE = os.path.join(config.DATA_DIR, "live_goalies.csv")

def fetch_and_build_goalie_ratings():
    """
    Pulls MoneyPuck's live goalie season stats and builds a GSAx/60 rating for every netminder.
    Regresses small samples (< 300 minutes) toward league average (0.00).
    """
    try:
        # Pull live season summary from MoneyPuck
        # Falls back to 2026/2025 season URL if needed
        urls = [
            "https://moneypuck.com/moneypuck/playerData/seasonSummary/2026/regular/goalies.csv",
            "https://moneypuck.com/moneypuck/playerData/seasonSummary/2025/regular/goalies.csv"
        ]
        
        headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/csv"}
        df = None
        for url in urls:
            try:
                resp = requests.get(url, headers=headers, timeout=15)
                if resp.status_code == 200 and len(resp.text) > 1000:
                    df = pd.read_csv(StringIO(resp.text))
                    break
            except Exception:
                continue

        if df is None or df.empty:
            # Fallback to local cache if offline
            if os.path.exists(GOALIES_CACHE):
                df = pd.read_csv(GOALIES_CACHE)
            else:
                return {}

        # Filter for all situations
        if 'situation' in df.columns:
            df = df[df['situation'] == 'all'].copy()

        # Find the column for GSAx
        # MoneyPuck columns can vary: 'goalsSavedAboveExpected' or 'flurryGoalsSavedAboveExpected'
        gsax_col = None
        for col in ['flurryGoalsSavedAboveExpected', 'goalsSavedAboveExpected']:
            if col in df.columns:
                gsax_col = col
                break

        # Find ice time column: 'icetime' or 'timeOnIce'
        toi_col = None
        for col in ['icetime', 'timeOnIce']:
            if col in df.columns:
                toi_col = col
                break

        if not gsax_col or not toi_col:
            return {}

        df['name_clean'] = df['name'].astype(str).str.strip().str.lower()
        df['icetime_mins'] = pd.to_numeric(df[toi_col], errors='coerce').fillna(0) / 60.0
        df['raw_gsax'] = pd.to_numeric(df[gsax_col], errors='coerce').fillna(0)

        # GSAx per 60 minutes
        df['gsax_per_60'] = df.apply(
            lambda r: (r['raw_gsax'] / (r['icetime_mins'] / 60.0)) if r['icetime_mins'] >= 60.0 else 0.0,
            axis=1
        )

        # Bayesian / Sample-size regression:
        # Weight rating toward 0.00 if goalie has played fewer than 300 minutes (approx 5 games)
        ratings = {}
        for _, r in df.iterrows():
            mins = r['icetime_mins']
            raw_rate = r['gsax_per_60']
            reg_weight = min(1.0, mins / 300.0)
            regressed_gsax = round(raw_rate * reg_weight, 3)
            # Clip between -0.75 and +0.75 to prevent small-sample blowups
            regressed_gsax = max(-0.75, min(0.75, regressed_gsax))
            ratings[r['name_clean']] = regressed_gsax

        # Cache locally
        os.makedirs(config.DATA_DIR, exist_ok=True)
        df[['name', 'icetime_mins', 'raw_gsax', 'gsax_per_60']].to_csv(GOALIES_CACHE, index=False)

        return ratings

    except Exception:
        return {}


def get_goalie_delta(away_name, home_name, ratings):
    """
    Returns (away_gsax, home_gsax, net_delta).
    Positive net_delta suppresses goals (lowers fair total).
    Negative net_delta increases goals (raises fair total).
    """
    def clean(n):
        if not n:
            return ""
        # Strip off (CONFIRMED), (PROJECTED), etc.
        return n.split("(")[0].strip().lower()

    a_clean = clean(away_name)
    h_clean = clean(home_name)

    # UNKNOWN netminders default cleanly to 0.00 (League Average)
    a_gsax = ratings.get(a_clean, 0.00)
    h_gsax = ratings.get(h_clean, 0.00)

    net_delta = round(a_gsax + h_gsax, 3)
    return a_gsax, h_gsax, net_delta


if __name__ == "__main__":
    r = fetch_and_build_goalie_ratings()
    print(f"Loaded {len(r)} goalie ratings.")
    print("Sample:", list(r.items())[:5])
