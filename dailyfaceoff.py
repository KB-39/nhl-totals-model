import requests
from bs4 import BeautifulSoup
import json
import config
from teams import normalize_team

def fetch_goalies():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    retrieved_at = config.get_utc_timestamp()
    
    try:
        response = requests.get(config.DFO_URL, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        goalies = []
        next_data = soup.find('script', id='__NEXT_DATA__')
        
        if next_data:
            data_json = json.loads(next_data.string)
            page_data = data_json.get("props", {}).get("pageProps", {}).get("data", [])
            
            if isinstance(page_data, list):
                for item in page_data:
                    # Home Goalie
                    home_team = item.get("homeTeamName")
                    home_goalie = item.get("homeGoalieName")
                    h_status = item.get("homeGoalieStatus") or item.get("homeGoalieConfirmed")
                    
                    if str(h_status).lower() in ["true", "confirmed", "1"]: h_status = "CONFIRMED"
                    elif str(h_status).lower() in ["false", "projected", "0"]: h_status = "PROJECTED"
                    elif not h_status: h_status = "UNKNOWN"
                    
                    if home_team and home_goalie:
                        goalies.append({
                            "retrieved_at_utc": retrieved_at,
                            "team": normalize_team(home_team),
                            "goalie_name": home_goalie,
                            "status": str(h_status).upper()
                        })
                        
                    # Away Goalie
                    away_team = item.get("awayTeamName")
                    away_goalie = item.get("awayGoalieName")
                    a_status = item.get("awayGoalieStatus") or item.get("awayGoalieConfirmed")
                    
                    if str(a_status).lower() in ["true", "confirmed", "1"]: a_status = "CONFIRMED"
                    elif str(a_status).lower() in ["false", "projected", "0"]: a_status = "PROJECTED"
                    elif not a_status: a_status = "UNKNOWN"
                    
                    if away_team and away_goalie:
                        goalies.append({
                            "retrieved_at_utc": retrieved_at,
                            "team": normalize_team(away_team),
                            "goalie_name": away_goalie,
                            "status": str(a_status).upper()
                        })
                        
        if goalies:
            return {"status": "GREEN", "goalies": goalies, "error": "", "snippet": ""}
        else:
            return {"status": "YELLOW", "goalies": [], "error": "Schema changed or no games today", "snippet": ""}
            
    except Exception as e:
        return {"status": "RED", "goalies": [], "error": str(e), "snippet": ""}
