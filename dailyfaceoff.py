import requests
from bs4 import BeautifulSoup
import json
import config
import time
import random
from teams import normalize_team

def fetch_goalies():
    # AGGRESSIVE CACHE BUSTING: Fake cookies and rotating browser versions
    headers = {
        "User-Agent": f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/{random.randint(110, 120)}.0.0.0 Safari/537.36",
        "Cache-Control": "no-cache, no-store, must-revalidate, max-age=0",
        "Pragma": "no-cache",
        "Cookie": f"visit_id={random.randint(100000, 999999)};"
    }
    retrieved_at = config.get_utc_timestamp()
    url = f"{config.DFO_URL}?bypass={random.random()}"
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        goalies = []
        next_data = soup.find('script', id='__NEXT_DATA__')
        
        if next_data:
            data_json = json.loads(next_data.string)
            page_data = data_json.get("props", {}).get("pageProps", {}).get("data", [])
            
            if isinstance(page_data, list):
                for item in page_data:
                    game_date = item.get("date")
                    if not game_date:
                        continue
                        
                    home_team = item.get("homeTeamName")
                    home_goalie = item.get("homeGoalieName")
                    h_raw = str(item.get("homeNewsStrengthName")).lower()
                    
                    if "confirm" in h_raw: h_status = "CONFIRMED"
                    elif h_raw != "none": h_status = "PROJECTED"
                    else: h_status = "UNKNOWN"
                    
                    if home_team and home_goalie:
                        goalies.append({
                            "retrieved_at_utc": retrieved_at,
                            "game_date": game_date,
                            "team": normalize_team(home_team),
                            "goalie_name": home_goalie,
                            "status": h_status
                        })
                        
                    away_team = item.get("awayTeamName")
                    away_goalie = item.get("awayGoalieName")
                    a_raw = str(item.get("awayNewsStrengthName")).lower()
                    
                    if "confirm" in a_raw: a_status = "CONFIRMED"
                    elif a_raw != "none": a_status = "PROJECTED"
                    else: a_status = "UNKNOWN"
                    
                    if away_team and away_goalie:
                        goalies.append({
                            "retrieved_at_utc": retrieved_at,
                            "game_date": game_date,
                            "team": normalize_team(away_team),
                            "goalie_name": away_goalie,
                            "status": a_status
                        })
                        
        if goalies:
            return {"status": "GREEN", "goalies": goalies, "error": "", "snippet": ""}
        else:
            return {"status": "YELLOW", "goalies": [], "error": "Schema changed or no games today", "snippet": ""}
            
    except Exception as e:
        return {"status": "RED", "goalies": [], "error": str(e), "snippet": ""}
