import requests
from bs4 import BeautifulSoup
import json
import config
import time
from teams import normalize_team

def fetch_goalies():
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Cache-Control": "no-cache, no-store, must-revalidate",
        "Pragma": "no-cache",
        "Expires": "0"
    }
    retrieved_at = config.get_utc_timestamp()
    timestamp_buster = int(time.time())
    url = f"{config.DFO_URL}?_nocache={timestamp_buster}"
    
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
                        
                    # Home Goalie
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
                        
                    # Away Goalie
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
