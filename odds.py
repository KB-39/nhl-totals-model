import requests
import config
from teams import normalize_team

def fetch_totals():
    if not config.ODDS_API_KEY:
        return {"status": "RED", "snapshots": [], "credits": "MISSING_KEY", "error": "No API Key"}
    
    # ADDED THE BOOKMAKERS FILTER FOR DRAFTKINGS & FANDUEL ONLY
    params = {
        "apiKey": config.ODDS_API_KEY,
        "regions": "us",
        "markets": "totals",
        "oddsFormat": "american",
        "bookmakers": "draftkings,fanduel"
    }
    
    try:
        response = requests.get(config.ODDS_API_URL, params=params, timeout=10)
        response.raise_for_status()
        
        req_used = response.headers.get("x-requests-used", "MISSING")
        req_rem = response.headers.get("x-requests-remaining", "MISSING")
        credit_info = f"Used: {req_used}, Remaining: {req_rem}"
        
        data = response.json()
        snapshots = []
        retrieved_at = config.get_utc_timestamp()
        
        for game in data:
            away = normalize_team(game.get("away_team"))
            home = normalize_team(game.get("home_team"))
            commence_time = game.get("commence_time")
            
            for book in game.get("bookmakers", []):
                book_name = book.get("key")
                book_last_update = book.get("last_update")
                
                for market in book.get("markets", []):
                    if market.get("key") == "totals":
                        over_price = under_price = total = "MISSING"
                        for outcome in market.get("outcomes", []):
                            if outcome.get("name") == "Over":
                                over_price = outcome.get("price")
                                total = outcome.get("point")
                            elif outcome.get("name") == "Under":
                                under_price = outcome.get("price")
                        
                        snapshots.append({
                            "retrieved_at_utc": retrieved_at,
                            "away_team": away,
                            "home_team": home,
                            "commence_time": commence_time,
                            "sportsbook": book_name,
                            "total": total,
                            "over_price": over_price,
                            "under_price": under_price,
                            "bookmaker_last_update": book_last_update
                        })
                        
        return {"status": "GREEN", "snapshots": snapshots, "credits": credit_info, "error": ""}
    except Exception as e:
        return {"status": "RED", "snapshots": [], "credits": "ERROR", "error": str(e)}
