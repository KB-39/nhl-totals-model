import requests
import config

def fetch_schedule():
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        response = requests.get(config.NHL_SCHEDULE_URL, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        games = []
        for date_obj in data.get("gameWeek", []):
            date_str = date_obj.get("date")
            for game in date_obj.get("games", []):
                if game.get("gameType") != 2: # Regular season only for now
                    continue
                games.append({
                    "game_id": game.get("id"),
                    "game_date": date_str,
                    "start_time_utc": game.get("startTimeUTC"),
                    "away_team": game.get("awayTeam", {}).get("abbrev", ""),
                    "home_team": game.get("homeTeam", {}).get("abbrev", ""),
                    "status": game.get("gameState")
                })
        return {"status": "GREEN", "games": games, "error": ""}
    except Exception as e:
        return {"status": "RED", "games": [], "error": str(e)}
